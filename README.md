# BookMaker | Persian PDF to EPUB

[راهنمای کامل فارسی](README.fa.md)

Turn a scanned Persian PDF into a reflowable, right-to-left EPUB with a clickable table of contents. Ketab v8 reads pages locally on a CPU or NVIDIA GPU. No Codex installation, chat account, API key or paid service is required. Internet access is needed for installation and any missing model files.

## Example · Persian fiction

[Input PDF](example/1Q84-Chapter-01.pdf) · [Generated EPUB](example/1Q84-Chapter-01.epub)

The same 44 pages from chapter one of Haruki Murakami’s *1Q84* (Persian translation by Mehdi Ghabraei) appear in both files. Compare the scanned chapter heading, paragraphs and line breaks with the reflowable EPUB. BookMaker generated this sample with Ketab v8 on NVIDIA CUDA without manual proofreading. To reproduce it after setup, drag the PDF from `example` onto `Start.cmd`. The new output goes into a separate folder beside the PDF.

The excerpt belongs to its respective rights holders and is excluded from any software license.

## First installation on Windows

1. Use 64-bit Windows 10 or 11 on an x64 PC. Allow several GB of free space, especially for GPU mode. Install [64-bit Python 3.12 from Python.org](https://www.python.org/downloads/release/python-31210/) using **Windows installer (64-bit)**. Enable the Python launcher and **Add Python to PATH**. In a new Command Prompt, run `py -3.12 --version`. It should say Python 3.12.x.
2. On GitHub select **Code → Download ZIP**. Right-click the ZIP, choose **Extract All** and open the extracted folder containing `Setup.cmd`. Use a short writable path such as `C:\Books\BookMaker`. Keep the files together. Do not run inside the ZIP.
3. Double-click **Setup.cmd**. Press **1** for CPU if unsure, including on Intel or AMD graphics. Press **2** for NVIDIA CUDA 13 with a compatible card and [up-to-date NVIDIA driver](https://www.nvidia.com/Download/index.aspx). GTX 1650 was tested. The GPU option adds roughly 1.3 GB of downloads. No separate CUDA Toolkit installation is needed.
4. Leave the window open until **Ready**. Setup creates a local virtual environment, installs the packages, fetches five ONNX files (about 215 MB) from [Ketab on Hugging Face](https://huggingface.co/iw4p/ketab-ocr), checks their SHA-256 hashes and loads the models. Completed model downloads are reused. The two modes have separate environments and share the weights. Rerun Setup to change mode.

## Convert a book

Copy one or more PDFs next to **Start.cmd**, double-click it, type the number of one PDF and press Enter. Alternatively drag one PDF onto Start.cmd or paste its full path at the prompt. No need to edit Python. The terminal reports page count, percent, seconds per page and estimated finish. Keep the PC awake until **DONE**. To stop, press Ctrl+C. Run again with the same file and folder to resume. Each completed page is saved. Changing devices reuses previously saved pages.

The result folder is next to the input PDF, named like `Novel-Ketab-<hash>`. To keep results off a flash drive, copy the PDF to your computer first.

| File | Purpose |
|---|---|
| Novel.epub | Open in an EPUB reader or send via [Send to Kindle](https://www.amazon.com/sendtokindle) |
| Full.txt | Raw text with PDF page numbers |
| TOC.txt | Detected contents with 1-based PDF page numbers |
| Empty-pages.txt | Check these pages for blank scans or missed text |
| pages/ | Per-page OCR cache, including heading candidates. Keep for resume and rebuild |
| run.lock | Prevents two processes writing the same book |

## Fix a table of contents without OCR

The program prefers PDF bookmarks when at least two pages are bookmarked. Otherwise it considers chapter keywords and detected headings near the top. It may add page-based navigation every 25 pages for long books without clear chapters. A chapter starting midway through a page can be missed. One entry per PDF page is supported.

Copy **TOC.txt** to **TOC-edit.txt** in the result folder. Edit the copy in Notepad as UTF-8. Use one PDF page number, a space and a title per line. Count the cover as page 1. Make sure Windows did not add a second .txt extension.

```text
1 مقدمه
12 فصل اول
47 فصل دوم
```

Save, close the EPUB reader and run Start with the same PDF again. To restore automatic detection, rename TOC-edit.txt. Rebuilds replace the generated EPUB, Full.txt and TOC.txt. Keep your own edits elsewhere.

## Troubleshooting

- **Launcher missing** — reinstall Python 3.12 x64 with the launcher. If you move the installed folder, extract a fresh copy and run Setup again.
- **Download failed** — check free space and access to PyPI, files.pythonhosted.org and Hugging Face. Rerun Setup. Do not disable certificate checks.
- **DLL error or CUDA unavailable** — install the [Microsoft VC++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe), update the NVIDIA driver or rerun Setup and select CPU. GPU mode checks that CUDA sessions load. Some operations still use CPU.
- **Permission or file error** — close other runs and the EPUB reader. Use an unencrypted PDF in a writable folder.
- **Quality** — optimized for single-column Persian books. Proofread names, numbers, paragraphs and multilingual text. Images, complex tables, original page layout and interactive footnotes are not reconstructed. Use material you have permission to process.

## Terminal alternative and project files

From Command Prompt in the extracted folder, run `Setup.cmd` once, then `Start.cmd "C:\Books\Novel.pdf"`. For a model-only download after CPU setup use `.venv-cpu\Scripts\python.exe -I models.py`. For GPU replace .venv-cpu with .venv-gpu. Start chooses the last successful mode stored in mode.txt.

- Setup.cmd and Start.cmd install and launch. requirements.txt pins shared dependencies. requirements-nvidia.txt pins NVIDIA wheels with hashes.
- models.py downloads verified weights. bookmaker.py handles OCR, caching, contents and EPUB validation.
- Based on [Ketab OCR](https://github.com/iw4p/ketab-ocr) 1.3.0 and the workflow in [Farsi OCR](https://github.com/ehsun-sh/Farsi_OCR). GPU mode substitutes ONNX Runtime GPU for the CPU package while loading Ketab. The weights and third-party binaries are downloaded separately under their own terms.

## Publishing

Use this folder alone as the repository root. Include the example folder only if authorized to distribute its contents. Include the two Markdown files, two CMD files, two Python files, two requirements files and .gitignore. Check `git status --short` before committing. Never add personal books, OCR results, environments or model files. The root allowlist in .gitignore also ignores new source files until explicitly added. Choose a project license before granting reuse rights.
