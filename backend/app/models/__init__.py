"""集中导入模型，确保 SQLAlchemy 能注册全部表。"""

from app.models.contract import Contract
from app.models.report import Report
from app.models.review import Review
from app.models.risk import RiskItem
from app.models.user import User

__all__ = ["User", "Contract", "Review", "RiskItem", "Report"]
