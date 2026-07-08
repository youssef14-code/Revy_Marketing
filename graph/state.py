"""
graph/state.py
"""

from typing import TypedDict, Optional


class AgentState(TypedDict, total=False):
    # ثابت من الـ webhook
    sender_id:      str
    user_message:   str

    # جاي من الداتابيز (Client) في بداية كل تشغيلة
    summary:         Optional[str]
    last_bot_reply:  Optional[str]

    # ناتج من الـ intent node وبيوجه الـ router
    intent:          Optional[str]   # "revy_info" | "booking"

    # بيتراكم بين الرسايل لحد ما يكتمل الحجز
    booking_lead:    Optional[dict]   # مثلاً: {name, phone, date, topic}
    booking_saved:   Optional[bool]

    # الناتج النهائي اللي هيتبعت للعميل
    response:        Optional[str]