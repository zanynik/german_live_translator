import json
import logging
from typing import List, Dict
import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from vosk import Model, KaldiRecognizer
from transformers import MarianMTModel, MarianTokenizer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
vosk_model = None
translation_model = None
translation_tokenizer = None

def load_models():
    """Loads Vosk and Marian models."""
    global vosk_model, translation_model, translation_tokenizer
    
    try:
        logger.info("Loading Vosk model...")
        # Assumes model is extracted in 'model' directory relative to this script
        import os
        model_path = os.path.join(os.path.dirname(__file__), "model")
        if not os.path.exists(model_path):
             # Fallback to CWD if not found (for backward compatibility or if run from backend dir)
             if os.path.exists("model"):
                 model_path = "model"
        
        vosk_model = Model(model_path)
        logger.info("Vosk model loaded.")
    except Exception as e:
        logger.error(f"Error loading Vosk model: {e}")
        # Fallback or exit? For now let's continue but it will fail later if not loaded
        
    try:
        logger.info("Loading Marian NMT model...")
        model_name = "Helsinki-NLP/opus-mt-de-en"
        translation_tokenizer = MarianTokenizer.from_pretrained(model_name)
        translation_model = MarianMTModel.from_pretrained(model_name)
        logger.info("Marian NMT model loaded.")
    except Exception as e:
        logger.error(f"Error loading Marian model: {e}")

@app.on_event("startup")
async def startup_event():
    load_models()

def translate_words(words: List[str]) -> List[Dict[str, str]]:
    """Translates a list of German words to English using Marian."""
    if not words or not translation_model or not translation_tokenizer:
        return []
    
    translations = []
    try:
        # Translate each word individually to ensure 1:1 mapping for the UI cards
        # Batching would be more efficient but might lose the 1:1 mapping if the model merges/splits tokens.
        # Let's try batching first but with force_translation? No, Marian is seq2seq.
        # To strictly get word-for-word, we must feed words individually.
        
        # Prepare batch
        batch = translation_tokenizer(words, return_tensors="pt", padding=True)
        
        # Generate
        gen = translation_model.generate(**batch)
        
        # Decode
        decoded = translation_tokenizer.batch_decode(gen, skip_special_tokens=True)
        
        for original, translated in zip(words, decoded):
            translations.append({
                "original": original,
                "translation": translated
            })
            
    except Exception as e:
        logger.error(f"Translation error: {e}")
        # Fallback to original words if translation fails
        for word in words:
            translations.append({
                "original": word,
                "translation": "?"
            })
            
    return translations

@app.websocket("/ws/transcribe")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connection accepted")
    
    if not vosk_model:
        logger.error("Vosk model not loaded")
        await websocket.close()
        return

    rec = KaldiRecognizer(vosk_model, 16000)
    
    try:
        while True:
            data = await websocket.receive_bytes()
            
            if rec.AcceptWaveform(data):
                # Committed result
                result_json = json.loads(rec.Result())
                text = result_json.get("text", "")
                
                if text:
                    # Split into words
                    words = text.split()
                    word_pairs = translate_words(words)
                    
                    response = {
                        "type": "committed",
                        "word_pairs": word_pairs
                    }
                    await websocket.send_json(response)
            else:
                # Partial result
                partial_json = json.loads(rec.PartialResult())
                partial_text = partial_json.get("partial", "")
                
                if partial_text:
                    # Translate partial text immediately
                    words = partial_text.split()
                    word_pairs = translate_words(words)

                    response = {
                        "type": "partial_translation",
                        "word_pairs": word_pairs
                    }
                    await websocket.send_json(response)
                
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"Error in websocket loop: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
