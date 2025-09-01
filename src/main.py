import os
import json
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from openai import OpenAI

# ========== CONFIG ==========
WORKDIR = "workdir"
CORPUS_FILE = f"{WORKDIR}/corpus.jsonl"
DENSE_EMB_FILE = f"{WORKDIR}/dense/embeddings.npy"
ID_MAP_FILE = f"{WORKDIR}/dense/id_map.json"

DENSE_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
RERANK_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"

TOPK_RETRIEVE = 20
TOPK_CONTEXT = 6
ALPHA = 0.6   # dense / bm25 融合权重
# ============================

def load_corpus():
    records = [json.loads(line) for line in open(CORPUS_FILE)]
    texts = [r["text"] for r in records]
    return records, texts

def build_bm25(texts):
    tokenized = [t.split() for t in texts]
    return BM25Okapi(tokenized)

def hybrid_search(query, bm25, embeddings, id_map, dense_model, alpha=ALPHA, topk=TOPK_RETRIEVE):
    # bm25 scores
    tokenized_q = query.split()
    bm25_scores = bm25.get_scores(tokenized_q)

    # dense scores
    q_emb = dense_model.encode([query], convert_to_numpy=True)[0]
    dense_scores = np.dot(embeddings, q_emb) / (np.linalg.norm(embeddings, axis=1) * np.linalg.norm(q_emb) + 1e-8)

    # hybrid
    scores = alpha * dense_scores + (1 - alpha) * bm25_scores
    topk_idx = np.argsort(scores)[::-1][:topk]
    return topk_idx, scores[topk_idx]

def rerank(query, candidates, cross_encoder, topk=TOPK_CONTEXT):
    pairs = [(query, c["text"]) for c in candidates]
    scores = cross_encoder.predict(pairs)
    ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
    return [c for c, s in ranked[:topk]]

def openai_answer(query, contexts):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ 未检测到 OPENAI_API_KEY 环境变量")
        return "【错误】未设置 OPENAI_API_KEY"

    client = OpenAI(api_key=api_key)

    context_str = "\n\n".join([f"[{c['chunk_id']}] {c['text']}" for c in contexts])
    prompt = f"""
你是一个金融问答助手。
以下是检索到的资料片段（带有 chunk_id 标注）：
{context_str}

请基于这些资料回答问题：{query}
如果答案来自特定片段，请在答案末尾列出来源 chunk_id。
    """.strip()

    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "system", "content": "你是专业的金融RAG助手，只能基于给定资料回答。"},
                  {"role": "user", "content": prompt}],
        temperature=0
    )
    return resp.choices[0].message.content

def main():
    print("=== 加载索引中 ===")
    records, texts = load_corpus()
    bm25 = build_bm25(texts)
    embeddings = np.load(DENSE_EMB_FILE)
    id_map = json.load(open(ID_MAP_FILE))
    dense_model = SentenceTransformer(DENSE_MODEL_NAME)
    try:
        cross_encoder = CrossEncoder(RERANK_MODEL_NAME)
    except Exception as e:
        print(f"⚠️ 重排模型加载失败，将跳过重排: {e}")
        cross_encoder = None

    print("=== 启动完成，输入你的问题（输入 /exit 退出） ===")
    while True:
        q = input("Q> ").strip()
        if q == "/exit":
            break
        if not q:
            continue

        idxs, _ = hybrid_search(q, bm25, embeddings, id_map, dense_model)
        candidates = [records[i] for i in idxs]
        if cross_encoder:
            contexts = rerank(q, candidates, cross_encoder)
        else:
            contexts = candidates[:TOPK_CONTEXT]

        answer = openai_answer(q, contexts)
        print("A>", answer)
        print("参考来源:", [c["chunk_id"] for c in contexts])

if __name__ == "__main__":
    main()
