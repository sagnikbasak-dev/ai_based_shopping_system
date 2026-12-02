import re
from dataclasses import dataclass
from typing import List

from sqlalchemy.orm import Session

from app.models.d3_catalog import Product
from app.services.ai.search import search_products


@dataclass
class ChatbotReply:
    content: str
    intent: str
    suggested_products: List[Product]
    escalated_to_human: bool = False
    fallback_used: bool = False


def _timeout_message(language: str) -> str:
    messages = {
        "en": "The AI assistant is taking longer than expected right now. Please browse trending products or contact Human Support (support@shopai.local) for immediate help.",
        "hi": "एआई सहायक को उत्तर देने में अधिक समय लग रहा है। कृपया लोकप्रिय उत्पाद देखें या तुरंत सहायता के लिए मानव सहायता (support@shopai.local) से संपर्क करें।",
        "bn": "এআই সহায়ক উত্তর দিতে একটু বেশি সময় নিচ্ছে। অনুগ্রহ করে জনপ্রিয় পণ্য দেখুন অথবা তাৎক্ষণিক সাহায্যের জন্য হিউম্যান সাপোর্টে (support@shopai.local) যোগাযোগ করুন।",
    }
    return messages.get(language, messages["en"])


def _human_escalation_message(language: str) -> str:
    messages = {
        "en": "I could not understand your request clearly. I have flagged this chat for Human Support (support@shopai.local / +91-1800-000-2026), or you can ask me about products, budgets, comparisons, orders, or returns.",
        "hi": "मैं आपका प्रश्न स्पष्ट रूप से समझ नहीं सका। मैंने इस चैट को मानव सहायता (support@shopai.local) के लिए चिह्नित कर दिया है, या आप मुझसे उत्पाद, बजट, तुलना, ऑर्डर या रिटर्न के बारे में पूछ सकते हैं।",
        "bn": "আমি আপনার প্রশ্নটি পরিষ্কারভাবে বুঝতে পারিনি। আমি এই চ্যাটটি হিউম্যান সাপোর্টের (support@shopai.local) জন্য চিহ্নিত করেছি, অথবা আপনি আমাকে পণ্য, বাজেট, তুলনা, অর্ডার বা রিটার্ন সম্পর্কে জিজ্ঞাসা করতে পারেন।",
    }
    return messages.get(language, messages["en"])


def generate_chatbot_reply(
    db: Session,
    *,
    message_text: str,
    language: str = "en",
    simulate_timeout: bool = False,
) -> ChatbotReply:
    """Process user query for the AI Shopping Assistant with comparison & timeout/human fallback."""
    if simulate_timeout:
        return ChatbotReply(
            content=_timeout_message(language),
            intent="service_timeout_fallback",
            suggested_products=[],
            escalated_to_human=True,
            fallback_used=True,
        )

    text = message_text.strip()
    lower = text.lower()

    # 1. Greeting intent
    if re.fullmatch(r"(hi|hello|hey|namaste|nomoshkar|good\s+(morning|evening|afternoon))[\s!?.]*", lower):
        greetings = {
            "en": "Hello! I am your ShopAI Assistant. Ask me to find products by budget, compare items side by side, or help with orders and returns.",
            "hi": "नमस्ते! मैं आपका ShopAI सहायक हूँ। आप मुझसे बजट के अनुसार उत्पाद खोजने, तुलना करने, या ऑर्डर व रिटर्न में मदद मांग सकते हैं।",
            "bn": "নমস্কার! আমি আপনার ShopAI সহায়ক। বাজেট অনুযায়ী পণ্য খুঁজতে, তুলনা করতে বা অর্ডার ও রিটার্ন সম্পর্কে জানতে আমাকে জিজ্ঞাসা করুন।",
        }
        return ChatbotReply(
            content=greetings.get(language, greetings["en"]),
            intent="greeting",
            suggested_products=[],
        )

    # 2. Human support explicit escalation
    if any(k in lower for k in ("human", "agent", "representative", "customer care", "support executive")):
        return ChatbotReply(
            content="Connecting you with Human Support. Your session is escalated — a support specialist will follow up via your registered email (support@shopai.local).",
            intent="human_escalation",
            suggested_products=[],
            escalated_to_human=True,
        )

    # 3. Order tracking / Return / Payment policy Q&A
    if any(k in lower for k in ("track", "delivery", "shipping", "where is my order")):
        return ChatbotReply(
            content="You can track any placed order in real time under My Orders -> Track Shipment (/orders). Each order shows live courier milestones from SwiftShip Express or BharatParcel.",
            intent="order_tracking_help",
            suggested_products=[],
        )

    if any(k in lower for k in ("return", "refund", "exchange", "replace")):
        return ChatbotReply(
            content="Eligible delivered items can be returned within their return window (typically 7 days for Electronics/Fashion/Books; Groceries are non-returnable). Open My Orders -> Request Return to start a refund.",
            intent="return_policy_help",
            suggested_products=[],
        )

    if any(k in lower for k in ("payment", "upi", "card", "cod", "net banking", "wallet", "promo")):
        return ChatbotReply(
            content="We support UPI, Credit/Debit Cards, Net Banking, Digital Wallets, and Cash on Delivery (COD). Apply promo codes like WELCOME10 at checkout.",
            intent="payment_help",
            suggested_products=[],
        )

    # 4. Comparison intent (e.g. "compare sony and boat" or "compare 1 and 2")
    if "compare" in lower or " vs " in lower or "versus" in lower:
        id_matches = [int(x) for x in re.findall(r"\b(\d+)\b", lower)]
        compared: List[Product] = []
        if len(id_matches) >= 2:
            compared = (
                db.query(Product)
                .filter(Product.id.in_(id_matches[:4]), Product.is_active.is_(True))
                .all()
            )
        else:
            # Extract keywords after removing compare/vs/and
            cleaned = re.sub(r"\b(compare|between|vs|versus|and|the|products)\b", " ", lower).strip()
            _, ranked = search_products(db, raw_query=cleaned or "headphones", limit=3)
            compared = [p for p, _, _ in ranked]

        if len(compared) >= 2:
            p1, p2 = compared[0], compared[1]
            cheaper = p1 if p1.price <= p2.price else p2
            higher_rated = p1 if p1.avg_rating >= p2.avg_rating else p2
            reply = (
                f"Here is a quick comparison between {p1.title} (₹{p1.price:,.0f}, {p1.avg_rating:.1f}★) "
                f"and {p2.title} (₹{p2.price:,.0f}, {p2.avg_rating:.1f}★): "
                f"{cheaper.title} is more budget-friendly, while {higher_rated.title} leads on rating. "
                f"View full spec comparison at /compare?ids={p1.id},{p2.id}."
            )
            return ChatbotReply(
                content=reply,
                intent="product_comparison",
                suggested_products=compared[:3],
            )

    # 5. Product search / budget / recommendation intent
    intent_data, ranked = search_products(db, raw_query=text, limit=3)
    if ranked:
        top_products = [p for p, _, _ in ranked]
        lines = [f"- {p.title} at ₹{p.price:,.0f} ({p.avg_rating:.1f}★) — /products/{p.id}" for p in top_products]
        prefix = "Here are the best matching products I found:"
        if intent_data.get("max_price") is not None:
            prefix = f"Here are top picks under ₹{intent_data['max_price']:,.0f}:"
        return ChatbotReply(
            content=f"{prefix}\n" + "\n".join(lines),
            intent="product_recommendation",
            suggested_products=top_products,
        )

    # 6. Unknown / Unmatched query -> polite fallback offering human support (SRS 3.2.5)
    return ChatbotReply(
        content=_human_escalation_message(language),
        intent="unknown_escalated",
        suggested_products=[],
        escalated_to_human=True,
        fallback_used=True,
    )
