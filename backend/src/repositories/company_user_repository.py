from typing import Any, Dict, List

from boto3.dynamodb.conditions import Key

from .base import DynamoRepository


class CompanyUserRepository(DynamoRepository):
    USER_INDEX = "GSI1"

    def link(self, company_id: str, user_id: str) -> None:
        item: Dict[str, Any] = {
            "CompanyId": company_id,
            "UserId": user_id,
        }
        self.put_item(
            item,
            condition_expression="attribute_not_exists(UserId)",
        )

    def unlink(self, company_id: str, user_id: str) -> None:
        self.delete_item({"CompanyId": company_id, "UserId": user_id})

    def list_users(self, company_id: str) -> List[Dict[str, Any]]:
        return self.query(Key("CompanyId").eq(company_id))

    def list_companies_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        return self.query(Key("UserId").eq(user_id), index_name=self.USER_INDEX)
