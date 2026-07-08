"""
graph/schemas/booking_schema.py
"""

from typing import Optional
from pydantic import BaseModel, Field


class BookingLead(BaseModel):
    name:  Optional[str] = Field(None, description="اسم العميل")
    phone: Optional[str] = Field(None, description="رقم تليفون العميل")
    date:  Optional[str] = Field(None, description="التاريخ/الميعاد المطلوب للـ meeting")
    topic: Optional[str] = Field(None, description="موضوع أو سبب الـ meeting")


class BookingResponse(BaseModel):
    reply:          str         = Field(..., description="الرد اللي هيتبعت للعميل")
    summary:        str         = Field(..., description="ملخص محدث للمحادثة كلها")
    lead:           BookingLead = Field(..., description="البيانات المجمعة لحد دلوقتي")
    confirmed:      bool        = Field(False, description="true لو العميل أكّد الحجز صراحة")
    ready_to_save:  bool        = Field(False, description="true لو كل الحقول المطلوبة اتجمعت")