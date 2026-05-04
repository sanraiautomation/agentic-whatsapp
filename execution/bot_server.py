import os
import requests
from fastapi import FastAPI, Request, Response, status
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Environment variables
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")

def get_joke_from_ai(prompt: str) -> str:
    """Gets a response from OpenRouter based on the user prompt."""
    if not OPENROUTER_API_KEY:
        return "I'm sorry, my AI brain is disconnected right now. (Missing OpenRouter API Key)"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "meta-llama/llama-3-8b-instruct", # Using a fast model for jokes
        "messages": [
            {"role": "system", "content": "You are a hilarious comedian. Your job is to tell a short, funny joke based on the user's message. Keep it brief and appropriate for WhatsApp."},
            {"role": "user", "content": prompt}
        ]
    }

    try:
        response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"Error fetching joke from OpenRouter: {e}")
        return "Oops, I couldn't think of a joke right now!"

def send_whatsapp_message(to_number: str, message_text: str):
    """Sends a text message back to the user via WhatsApp Cloud API."""
    if not WHATSAPP_ACCESS_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        print("Missing WhatsApp credentials. Cannot send message.")
        return

    url = f"https://graph.facebook.com/v25.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": message_text}
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        print(f"Message sent successfully to {to_number}")
    except Exception as e:
        print(f"Error sending WhatsApp message: {e}")
        if hasattr(e, 'response') and e.response is not None:
             print(e.response.text)

@app.get("/webhook")
async def verify_webhook(request: Request):
    """WhatsApp verifies the webhook URL by sending a GET request."""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode and token:
        if mode == "subscribe" and token == WHATSAPP_VERIFY_TOKEN:
            print("WEBHOOK_VERIFIED")
            return Response(content=challenge, status_code=status.HTTP_200_OK)
        else:
            return Response(status_code=status.HTTP_403_FORBIDDEN)
    
    return Response(status_code=status.HTTP_400_BAD_REQUEST)

@app.post("/webhook")
async def handle_whatsapp_message(request: Request):
    """Receives incoming messages from WhatsApp."""
    try:
        body = await request.json()
    except Exception:
        return Response(status_code=status.HTTP_400_BAD_REQUEST)

    # Check if this is a WhatsApp API event
    if body.get("object") == "whatsapp_business_account":
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                
                # Check if it's a new message
                if "messages" in value:
                    for message in value["messages"]:
                        # We only handle text messages for now
                        if message.get("type") == "text":
                            sender_number = message["from"]
                            message_body = message["text"]["body"]
                            
                            print(f"Received message from {sender_number}: {message_body}")
                            
                            # 1. Get a joke from OpenRouter based on the message
                            ai_response = get_joke_from_ai(message_body)
                            
                            # 2. Send it back to WhatsApp
                            send_whatsapp_message(sender_number, ai_response)

    # Always return a 200 OK so WhatsApp doesn't retry the delivery
    return Response(content="EVENT_RECEIVED", status_code=status.HTTP_200_OK)

# Modal Deployment Configuration
import modal

app_modal = modal.App("whatsapp-joke-bot")
image = modal.Image.debian_slim().pip_install("fastapi", "uvicorn", "requests", "python-dotenv")

@app_modal.function(image=image, secrets=[modal.Secret.from_dotenv()])
@modal.asgi_app()
def web_api():
    return app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
