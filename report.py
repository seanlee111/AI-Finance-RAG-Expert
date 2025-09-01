import os, zipfile, pathlib, urllib.request, ssl

urls = [
  # --- US ---
  ("Apple_2024_10K.pdf", "https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm"),  # HTML; sec 会跳转，下面再尝试PDF直链
  ("Apple_2024_10K_pdf.pdf", "https://s2.q4cdn.com/470004039/files/doc_earnings/2024/q4/filing/10-Q4-2024-As-Filed.pdf"),
  ("Microsoft_2024_10K.pdf", "https://microsoft.gcs-web.com/static-files/1c864583-06f7-40cc-a94d-d11400c83cc8"),
  ("Alphabet_2024_10K.pdf", "https://abc.xyz/assets/77/51/9841ad5c4fbe85b4440c47a4df8d/goog-10-k-2024.pdf"),
  ("Amazon_2024_10K.pdf", "https://ir.aboutamazon.com/sec-filings/sec-filings-details/default.aspx?FilingId=18165478"),
  ("NVIDIA_FY2025_10K.pdf", "https://s201.q4cdn.com/141608511/files/doc_financials/2025/q4/177440d5-3b32-4185-8cc8-95500a9dc783.pdf"),
  ("Meta_2024_10K.html", "https://www.sec.gov/Archives/edgar/data/1326801/000132680125000017/meta-20241231.htm"),
  ("Tesla_2024_10K.html", "https://www.sec.gov/Archives/edgar/data/1318605/000162828025003063/tsla-20241231.htm"),
  ("Tesla_2024_10K_A.pdf", "https://ir.tesla.com/_flysystem/s3/sec/000110465925042659/tm252787d2_10ka-gen.pdf"),
  ("Berkshire_2024_AR.pdf", "https://www.berkshirehathaway.com/2024ar/2024ar.pdf"),
  ("JPM_2024_10K.pdf", "https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/quarterly-earnings/2024/4th-quarter/corp-10k-2024.pdf"),
  ("ExxonMobil_2024_10K.pdf", "https://investor.exxonmobil.com/sec-filings/annual-reports/content/0000034088-25-000010/0000034088-25-000010.pdf"),

  # --- China ---
  ("Alibaba_FY2025_AR.pdf", "https://www.alibabagroup.com/ir-financial-reports-financial-results"),
  ("Tencent_2024_AR.pdf", "https://static.www.tencent.com/uploads/2025/04/08/1132b72b565389d1b913aea60a648d73.pdf"),
  ("Meituan_2024_AR.pdf", "https://media-meituan.todayir.com/202505020944401774654665_en.pdf"),
  ("BYD_2024_AR.pdf", "https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0324/2025032401238.pdf"),
  ("Xiaomi_2024_AR.pdf", "https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2025/04/24/5-27-15/%E8%8B%B1%E6%96%87.pdf"),
  ("ICBC_2024_AR.pdf", "https://www.icbc-ltd.com/en/page/1089249049481998336.html"),
  ("CCB_2024_AR.pdf", "https://en.ccb.com/eng/2025-04/25/article_2025042511440471998.shtml"),
  ("PetroChina_2024_AR.pdf", "https://www.petrochina.com.cn/ptr/rdxx/202504/09bf572f6d2d45edbf2da8a055711480/files/388c17360377474ea5ebca247d8aeee1.pdf"),
  ("Baidu_2024_AR.pdf", "https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0328/2025032802704.pdf"),
  ("PingAn_2024_AR.pdf", "https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0319/2025031900856.pdf"),
  ("ChinaMobile_2024_AR.pdf", "https://www.chinamobileltd.com/en/ir/reports/ar2024.pdf"),
  ("CMB_2024_AR.pdf", "https://s3gw.cmbimg.com/lb50.01-cmbweb-prd/cmbir/20250416/8bd63920-ac65-472e-b0ef-ddaee4ec44ab.pdf"),
]

# 有些是“下载页”而非直链 PDF（如 Amazon/Alibaba/ICBC/CCB 等）。
# 脚本仍会尝试下载；若得到 HTML，请手动打开该文件并获取页面中的 PDF 链接重新下载。
# 这样做的目的是把所有目标都集中在一个文件夹，后续可以补充替换成真正 PDF。

ssl._create_default_https_context = ssl._create_unverified_context

outdir = pathlib.Path("annual_reports_20")
outdir.mkdir(exist_ok=True)
for name, url in urls:
    dest = outdir / name
    try:
        print("downloading:", name)
        urllib.request.urlretrieve(url, dest.as_posix())
    except Exception as e:
        print("FAILED:", name, url, e)

zip_path = pathlib.Path("annual_reports_20.zip")
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for p in outdir.iterdir():
        zf.write(p, arcname=p.name)

print("ZIP created at:", zip_path.resolve())
