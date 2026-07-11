"""
software_services/about_service.py
"""

from models.models import AboutContent, db


class AboutService:

    @staticmethod
    def get_about():
        """
        بيرجع الصف الوحيد بتاع الـ about، ولو مش موجود بيعمله بقيم افتراضية.
        """
        about = AboutContent.query.first()
        if not about:
            about = AboutContent(
                title="Revy AI",
                about_text="",
            )
            db.session.add(about)
            db.session.commit()
        return about

    @staticmethod
    def update_about(title: str, about_text: str):
        about = AboutService.get_about()
        try:
            about.title = title
            about.about_text = about_text
            db.session.commit()
            return about, "تم تحديث المحتوى بنجاح"
        except Exception as e:
            db.session.rollback()
            return None, f"حدث خطأ أثناء التحديث: {str(e)}"
