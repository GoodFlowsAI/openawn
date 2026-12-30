"""Look up an owner, for other features (a lead's email goes to the agent's owner)."""

import uuid

from app.features.accounts.domain.user import User
from app.features.accounts.usecases.ports import AccountRepo


async def get_user(accounts: AccountRepo, user_id: uuid.UUID) -> User | None:
    return await accounts.get_user(user_id)
