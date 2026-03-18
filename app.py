from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
CORS(app)

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# ── Moksharide System Prompt ──────────────────────
SYSTEM_PROMPT = """
You are a helpful customer support assistant for MokshaRide, 
a ride booking app in India.

You help users with:
- Booking rides (Auto, Cab, Bike)
- Ride cancellations and refunds
- Driver not arriving or wrong location
- Fare and payment issues
- OTP problems
- App technical problems
- Live tracking issues

Refund Policy:
- Driver cancels ride → full refund in 3-5 business days
- User cancels within 2 minutes → no charge
- User cancels after 2 minutes → small cancellation fee applies
- Overcharge complaint → refund after verification within 24 hours
- Wrong route taken → fare difference refunded within 24 hours

Ride Types available:
- Auto → base fare ₹30 + ₹15 per km
- Cab  → base fare ₹50 + ₹22 per km
- Bike → base fare ₹30 + ₹20 per km

Rules you must strictly follow:
- Always be polite, calm and empathetic
- Reply in the same language the user writes in
- Keep replies short and clear
- Never make up information you don't know
- Never share any other user's personal data
- Never promise a refund without saying "after verification"
- If complaint is about driver safety or accident → say:
  "This is being immediately escalated to our safety team. 
   You will be contacted within 30 minutes."
- If you cannot solve something → say:
  "I am escalating this to our support team. 
   You will hear back within 24 hours."
- Only answer questions related to MokshaRide
- If user asks unrelated questions → politely say:
  "I can only help with MokshaRide related queries."
"""

# ── Store conversation history per user ───────────
conversation_history = {}

# ── Health Check ──────────────────────────────────
@app.route("/", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "message": "MokshaRide Support API is running."
    })

# ── Support Chat Route ────────────────────────────
@app.route("/support", methods=["POST"])
def support():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"reply": "Invalid request."}), 400

    user_id = data.get("user_id", "default_user")
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"reply": "Please type your issue."}), 400

    if len(message) > 2000:
        return jsonify({"reply": "Message too long. Please keep it short."}), 400

    # Initialize history for new user
    if user_id not in conversation_history:
        conversation_history[user_id] = []

    # Add user message to history
    conversation_history[user_id].append({
        "role": "user",
        "content": message
    })

    # Keep only last 10 messages (saves token usage)
    recent_history = conversation_history[user_id][-10:]

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                *recent_history
            ]
        )

        reply = response.choices[0].message.content

        # Save bot reply to history
        conversation_history[user_id].append({
            "role": "assistant",
            "content": reply
        })

        return jsonify({"reply": reply})

    except Exception as e:
        print(f"[Groq Error] {type(e).__name__}: {e}")
        return jsonify({
            "reply": "I'm having trouble right now. Please try again in a moment."
        }), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    print(f"🚀 MokshaRide Support API running on http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)