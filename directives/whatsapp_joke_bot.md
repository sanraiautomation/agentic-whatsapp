# WhatsApp Joke Bot Directive

## Goal
To run a server that listens for incoming WhatsApp messages via Webhooks, passes the user's message to an AI Agent (via OpenRouter), and sends the generated AI response (a joke, typically) back to the user on WhatsApp.

## Inputs
- **WhatsApp Webhook Verification (GET)**: WhatsApp sends a `hub.verify_token` and `hub.challenge` to verify the endpoint.
- **WhatsApp Message Webhook (POST)**: JSON payload from WhatsApp containing the sender's phone number and the text of their message.

## Outputs
- **HTTP 200 OK**: Required response back to WhatsApp for every received webhook, acknowledging receipt.
- **WhatsApp Message POST**: An outbound HTTP POST request to the WhatsApp Cloud API (`messages` endpoint) containing the generated joke and the user's phone number.

## Tools / Scripts
- `execution/bot_server.py`: A FastAPI server that implements the logic.

## Logic Flow
1. **Webhook Reception**: FastApi app listens on `/webhook`.
2. **Verification**: If it's a `GET` request, verify `hub.verify_token` against `WHATSAPP_VERIFY_TOKEN` in `.env` and return the `hub.challenge`.
3. **Message Parsing**: If it's a `POST` request, extract `from` (sender phone number) and `text` (message body).
4. **AI Generation**: Send the `text` to OpenRouter's API using `OPENROUTER_API_KEY`. Instruct the AI to respond to the prompt (e.g., generate a joke).
5. **Send Reply**: Take the AI's response text and POST it back using `WHATSAPP_ACCESS_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID` to the WhatsApp Cloud API.

## Edge Cases & Rules
- Ignore non-text messages (images, voice notes) for now.
- Ignore status update payloads (messages where the text is empty but delivery status is provided).
- Must always return a 200 status quickly to prevent WhatsApp from retrying the webhook.
