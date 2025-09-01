import os
import json
import hashlib
import pathlib
from datetime import datetime

import pdfplumber
from tqdm import tqdm
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
import numpy as np

# ========== CONFIG ==========
DATA_DIR = pathlib.Path("data")
WORKDIR = pathlib.Path("workdir")
CORPUS_FILE = WORKDIR / "corpus.jsonl"
MANIFEST_FILE = WORKDIR / "manifest.json"
DENSE_EMB_FILE = WORKDIR / "dense" / "embeddings.npy"
ID_MAP_FILE = WORKDIR / "dense" / "id_map.json"
# Chunk params
CHUNK_SIZE = 512
CHUNK_OVERLAP = 64
# Embedding model
DENSE_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
# ============================

def ensure_dirs():
    (WORKDIR / "dense").mkdir(parents=True, exist_ok=True)

def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            h.update(chunk)
    return h.hexdigest()

def load_manifest():
    if MANIFEST_FILE.exists():
        return json.load(open(MANIFEST_FILE))
    return {}

def save_manifest(manifest):
    json.dump(manifest, open(MANIFEST_FILE, "w"), indent=2, ensure_ascii=False)

def extract_text_from_pdf(pdf_path):
    texts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            texts.append(page.extract_text() or "")
    return "\n".join(texts)

def chunk_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = words[i:i+size]
        chunks.append(" ".join(chunk))
        i += size - overlap
    return chunks

def main():
    ensure_dirs()
    manifest = load_manifest()
    updated_manifest = {}
    corpus = []
    id_map = []

    # Step 1. 扫描 data/ 下的 pdf
    pdf_files = sorted(DATA_DIR.glob("*.pdf"))
    print(f"发现 {len(pdf_files)} 份 PDF")

    for pdf_file in tqdm(pdf_files, desc="Processing PDFs"):
        md5 = md5_file(pdf_file)
        prev_md5 = manifest.get(str(pdf_file), {}).get("md5")
        if prev_md5 == md5:
            # 文件未变更，跳过
            continue

        # Step 2. 解析
        text = extract_text_from_pdf(pdf_file)
        # Step 3. 切块
        chunks = chunk_text(text)
        for idx, chunk in enumerate(chunks):
            record = {
                "doc_id": str(pdf_file.name),
                "chunk_id": f"{pdf_file.name}#chunk{idx}",
                "text": chunk,
                "md5": md5,
                "created_at": datetime.now().isoformat()
            }
            corpus.append(record)
            id_map.append(record["chunk_id"])

        updated_manifest[str(pdf_file)] = {"md5": md5, "n_chunks": len(chunks)}

    # Step 4. 合并 corpus.jsonl
    if CORPUS_FILE.exists():
        with open(CORPUS_FILE, "r") as f:
            old_records = [json.loads(line) for line in f]
    else:
        old_records = []

    # 保留旧的未变更记录
    old_records_dict = {r["chunk_id"]: r for r in old_records}
    for r in corpus:
        old_records_dict[r["chunk_id"]] = r
    merged_records = list(old_records_dict.values())

    with open(CORPUS_FILE, "w") as f:
        for r in merged_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Step 5. 构建稠密向量索引
    model = SentenceTransformer(DENSE_MODEL_NAME)
    texts = [r["text"] for r in merged_records]
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=True)
    np.save(DENSE_EMB_FILE, embeddings)
    json.dump([r["chunk_id"] for r in merged_records], open(ID_MAP_FILE, "w"), indent=2)

    # Step 6. 更新 manifest
    manifest.update(updated_manifest)
    save_manifest(manifest)
    print(f"处理完成：总计 {len(merged_records)} 个 chunks")

if __name__ == "__main__":
    main()
