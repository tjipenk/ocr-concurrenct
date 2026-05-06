"""
Mock LLM Server for testing the OCR concurrent API.
This simulates an LLM server that processes files and returns OCR results.
"""
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse
import uvicorn
import asyncio
import time
from typing import Dict, Any

app = FastAPI(title="Mock LLM Server", version="1.0.0")

@app.post("/process")
async def process_file(
    file: UploadFile = File(...),
    task_id: str = Form(...),
    user_id: str = Form(...)
):
    """
    Mock endpoint that simulates processing a file with an LLM.
    Returns OCR-like results after a simulated processing delay.
    """
    # Simulate processing time (2-5 seconds)
    processing_time = 2 + (hash(task_id) % 3)  # Deterministic but varied processing time
    await asyncio.sleep(processing_time)
    
    # Generate mock OCR result based on filename
    filename = file.filename.lower()
    
    if "invoice" in filename:
        mock_result = {
            "text": "INVOICE #12345\nDate: 2026-05-06\nAmount Due: $1,250.00\nVendor: Acme Corp\nDescription: Professional Services",
            "confidence": 0.95,
            "fields": {
                "invoice_number": "12345",
                "date": "2026-05-06",
                "amount_due": 1250.00,
                "vendor": "Acme Corp"
            }
        }
    elif "receipt" in filename:
        mock_result = {
            "text": "RECEIPT\nStore: Best Market\nDate: 2026-05-05\nTotal: $45.67\nItems:\n- Milk: $3.99\n- Bread: $2.50\n- Eggs: $4.25",
            "confidence": 0.92,
            "fields": {
                "store": "Best Market",
                "date": "2026-05-05",
                "total": 45.67,
                "items": ["Milk", "Bread", "Eggs"]
            }
        }
    else:
        mock_result = {
            "text": f"OCR processed content of {filename}\nThis is a mock OCR result.\nThe file was processed successfully by the LLM server.\nProcessing time: {processing_time}s",
            "confidence": 0.88,
            "fields": {
                "filename": filename,
                "processing_time_seconds": processing_time
            }
        }
    
    return JSONResponse(content={
        "status": "success",
        "task_id": task_id,
        "user_id": user_id,
        "filename": file.filename,
        "processing_time_seconds": processing_time,
        "ocr_result": mock_result
    })

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "mock-llm-server"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)