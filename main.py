from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from scraper import scrape_exact_match

app = FastAPI()


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok"})


@app.get("/google-lens")
async def google_lens(imageUrl: str = Query(None)):
    if not imageUrl:
        raise HTTPException(status_code=400, detail="imageUrl query parameter is required")
    try:
        html = await scrape_exact_match(imageUrl)
        return HTMLResponse(content=html, status_code=200)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scraper failed: {e}")
