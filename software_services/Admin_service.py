from models import Admin, db


class AdminService:

    @staticmethod
    def create_admin(username, password):
        existing = Admin.query.filter_by(username=username).first()
        if existing:
            return None, "هذا الادمن موجود بالفعل"
        try:
            new_admin = Admin(username=username, password=password)
            db.session.add(new_admin)
            db.session.commit()
            return new_admin, "تم إنشاء الادمن بنجاح"
        except Exception as e:
            db.session.rollback()
            return None, f"حدث خطأ أثناء إنشاء الادمن: {str(e)}"

    @staticmethod
    def authenticate(username, password):
        admin = Admin.query.filter_by(username=username).first()
        if not admin:
            return None, "اسم المستخدم غير صحيح"
        if not admin.check_password(password):
            return None, "كلمة المرور غير صحيحة"
        return admin, "تم تسجيل الدخول بنجاح"

    @staticmethod
    def get_admin_by_id(admin_id):
        return Admin.query.get(admin_id)