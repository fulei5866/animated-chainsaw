"""Notification services."""
import logging
logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self): pass
    def send_email(self, recipient, subject, message): logger.info(f"Email sent to {recipient}")
    def send_sms(self, phone, message): logger.info(f"SMS sent to {phone}")
    def send_alert(self, recipient, subject, message): self.send_email(recipient, subject, message)

_service = NotificationService()
def send_email(recipient, subject, message): _service.send_email(recipient, subject, message)
def send_alert(recipient, subject, message): _service.send_alert(recipient, subject, message)
