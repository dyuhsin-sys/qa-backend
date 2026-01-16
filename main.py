import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai  # 注意：這是 2026 新版 SDK 寫法
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

# 檢查必要的環境變數
required_env_vars = {
    "GOOGLE_API_KEY": os.getenv("GOOGLE_API_KEY"),
    "SUPABASE_URL": os.getenv("SUPABASE_URL"),
    "SUPABASE_KEY": os.getenv("SUPABASE_KEY")
}

missing_vars = [key for key, value in required_env_vars.items() if not value]
if missing_vars:
    raise ValueError(
        f"缺少必要的環境變數: {', '.join(missing_vars)}\n"
        "請確認 .env 檔案存在且包含以下變數:\n"
        "- GOOGLE_API_KEY\n"
        "- SUPABASE_URL\n"
        "- SUPABASE_KEY"
    )

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化新版 Gemini Client
try:
    client = genai.Client(api_key=required_env_vars["GOOGLE_API_KEY"])
    supabase = create_client(
        required_env_vars["SUPABASE_URL"], 
        required_env_vars["SUPABASE_KEY"]
    )
except Exception as e:
    raise RuntimeError(f"初始化客戶端失敗: {str(e)}")

class ChatRequest(BaseModel):
    message: str

@app.get("/")
async def root():
    return {
        "message": "QA Backend API",
        "endpoints": {
            "/chat": "POST - 發送問題並獲得回答",
            "/docs": "GET - API 文檔 (Swagger UI)",
            "/redoc": "GET - API 文檔 (ReDoc)"
        },
        "usage": {
            "method": "POST",
            "url": "/chat",
            "body": {"message": "您的問題"}
        }
    }

@app.post("/chat")
async def chat(request: ChatRequest):
    user_query = request.message
    print(f"\n[收到提問] {user_query}")

    try:
        # 1. 產生向量 (新版語法)
        print("1. 正在產生向量...")
        emb_res = client.models.embed_content(
            model="text-embedding-004",
            contents=user_query
        )
        query_vector = emb_res.embeddings[0].values
        print("   [OK] 向量產生成功")

        # 2. 檢索 Supabase
        print("2. 正在檢索資料庫...")
        rpc_res = supabase.rpc("match_documents", {
            "query_embedding": query_vector,
            "match_threshold": 0.3, # 降低門檻測試
            "match_count": 3
        }).execute()
        
        documents = rpc_res.data
        print(f"   [OK] 檢索完成，找到 {len(documents)} 筆參考資料")

        # 3. 呼叫 Gemini 生成答案
        print("3. 正在生成回答...")
        context = "\n".join([d['content'] for d in documents]) if documents else "無參考資料"
        
        prompt = f"請根據資料回答問題：\n資料：{context}\n問題：{user_query}"
        
        # 嘗試多個模型作為備選（如果某個模型配額用盡，嘗試下一個）
        models_to_try = [
            "models/gemini-2.5-flash",
            "models/gemini-2.0-flash",
            "models/gemini-flash-latest"
        ]
        
        response = None
        last_error = None
        
        for model_name in models_to_try:
            try:
                print(f"   嘗試使用模型: {model_name}")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                print(f"   [OK] 使用 {model_name} 生成成功")
                break
            except Exception as model_error:
                last_error = model_error
                error_str = str(model_error)
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
                    print(f"   [警告] {model_name} 配額用盡，嘗試下一個模型...")
                    continue
                else:
                    # 其他錯誤直接拋出
                    raise
        
        if response is None:
            raise Exception(f"所有模型都無法使用。最後的錯誤: {str(last_error)}")
        
        print("   [OK] 回答生成成功")
        return {"answer": response.text, "sources": documents}
#------------------------------------------------------
    except Exception as e:
        # 關鍵：將詳細錯誤印在 Terminal 裡
        error_type = type(e).__name__
        error_msg = str(e)
        print(f"[錯誤] 出錯了！錯誤類型: {error_type}")
        print(f"[錯誤] 錯誤訊息: {error_msg}")
        
        # 針對配額錯誤提供更友好的訊息
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg or "quota" in error_msg.lower():
            user_friendly_msg = "API 配額已用盡，請稍後再試或檢查您的 API 配額設定。"
        else:
            user_friendly_msg = error_msg
        
        raise HTTPException(status_code=500, detail=user_friendly_msg)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)