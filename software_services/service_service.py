"""
services/service_service.py
CRUD functions for the Service model.
"""

from models import db, Service


class ServiceService:

    @staticmethod
    def create_service(name: str, description: str) -> Service:
        service = Service(name=name, description=description)
        db.session.add(service)
        db.session.commit()
        return service

    @staticmethod
    def get_all_services() -> list[Service]:
        return Service.query.order_by(Service.created_at.desc()).all()

    @staticmethod
    def get_service_by_id(service_id: int) -> Service | None:
        return Service.query.get(service_id)

    @staticmethod
    def update_service(service_id: int, name: str = None, description: str = None) -> Service | None:
        service = Service.query.get(service_id)
        if not service:
            return None

        if name is not None:
            service.name = name
        if description is not None:
            service.description = description

        db.session.commit()
        return service

    @staticmethod
    def delete_service(service_id: int) -> bool:
        service = Service.query.get(service_id)
        if not service:
            return False

        db.session.delete(service)
        db.session.commit()
        return True