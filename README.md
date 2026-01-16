# QA Backend - RAG 問答系統

這是一個基於 FastAPI 的 RAG (Retrieval-Augmented Generation) 問答系統後端，使用 Google Gemini AI 和 Supabase 向量資料庫。

## 功能特點

- 🔍 **向量檢索**: 使用 Google Gemini 的 text-embedding-004 模型進行語義搜尋
- 🤖 **智能回答**: 使用 Gemini 2.5/2.0 Flash 模型生成回答
- 📊 **資料庫整合**: 使用 Supabase 進行向量相似度搜尋
- 🔄 **自動備選**: 當某個模型配額用盡時，自動切換到其他可用模型
- 🌐 **CORS 支援**: 支援跨網域請求

## 技術棧

- **FastAPI**: Web 框架
- **Google Gemini AI**: 向量嵌入和文本生成
- **Supabase**: 向量資料庫和相似度搜尋
- **Python 3.12+**: 程式語言

## 安裝步驟

1. 克隆倉庫：
```bash
git clone https://github.com/elsa0603/qa-backend.git
cd qa-backend
```

2. 創建虛擬環境：
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. 安裝依賴：
```bash
pip install -r requirements.txt
```

4. 設定環境變數：
創建 `.env` 檔案並填入以下內容：
```
GOOGLE_API_KEY=your_google_api_key
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
```

5. 執行資料匯入（首次使用）：
```bash
python ingest.py
```

6. 啟動服務：
```bash
python main.py
```

服務將在 `http://localhost:8000` 啟動。

## API 端點

### GET `/`
返回 API 基本資訊和使用說明。

### POST `/chat`
發送問題並獲得回答。

**請求格式：**
```json
{
  "message": "您的問題"
}
```

**回應格式：**
```json
{
  "answer": "AI 生成的回答",
  "sources": [
    {
      "id": 1,
      "content": "參考資料內容",
      "metadata": {...},
      "similarity": 0.85
    }
  ]
}
```

### GET `/docs`
Swagger UI API 文檔頁面。

### GET `/redoc`
ReDoc API 文檔頁面。

## 專案結構

```
qa-backend/
├── main.py              # FastAPI 主應用程式
├── ingest.py            # 資料匯入腳本
├── QA.csv              # 問答資料集
├── requirements.txt     # Python 依賴套件
├── .gitignore          # Git 忽略檔案
└── README.md           # 專案說明文件
```

## 環境變數說明

- `GOOGLE_API_KEY`: Google Gemini API 金鑰
- `SUPABASE_URL`: Supabase 專案 URL
- `SUPABASE_KEY`: Supabase API 金鑰

## 注意事項

- 確保 Supabase 資料庫中已建立 `match_documents` RPC 函數
- 首次使用前需要執行 `ingest.py` 匯入資料
- `.env` 檔案不應提交到版本控制系統

## 授權

MIT License
