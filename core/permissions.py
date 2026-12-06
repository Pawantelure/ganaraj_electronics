
import logging

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from jose import jwt, JWTError

from sqlalchemy.orm import Session

from core.config import settings
from db.session import get_db

from services.token_service import get_token_subject


logger = logging.getLogger(__name__)


bearer_scheme = HTTPBearer(
    auto_error=False
)


# =====================================================
# AUTHENTICATION
# =====================================================

def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme)
    ],
    db: Session = Depends(get_db)
):

    # 1. Check token exists

    if credentials is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )


    token = credentials.credentials


    # 2. Decode JWT

    try:

        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )

        subject_id = payload.get("sub")
        role = payload.get("role")


        # 3. Validate token claims

        if subject_id is None or role is None:

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )


        # 4. Allow only supported token types

        if role not in ("ADMIN", "CUSTOMER"):

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token role"
            )


        # 5. Convert ID to integer

        try:

            subject_id = int(subject_id)

        except (ValueError, TypeError):

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token subject"
            )


    except JWTError:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )


    # 6. Get user from correct table
    #
    # ADMIN    -> admins table
    # CUSTOMER -> customers table

    user = get_token_subject(
        db=db,
        subject_id=subject_id,
        subject_type=role
    )


    if user is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )


    # 7. Return authenticated identity

    return {
        "user": user,
        "user_id": subject_id,
        "role": role
    }
    
###########################################
def get_optional_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme)
    ],
    db: Session = Depends(get_db)
):
    if credentials is None:
        return None

    try:
        return get_current_user(credentials=credentials, db=db)
    except HTTPException:
        return None


# =====================================================
# AUTHORIZATION
# =====================================================

def require_roles(*allowed_roles: str):

    def role_checker(
        current_user: Annotated[
            dict,
            Depends(get_current_user)
        ]
    ):

        if current_user["role"] not in allowed_roles:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource"
            )

        return current_user

    return role_checker


# =====================================================
# REUSABLE DEPENDENCIES
# =====================================================

AdminOnly = Annotated[
    dict,
    Depends(require_roles("ADMIN"))
]


CustomerOnly = Annotated[
    dict,
    Depends(require_roles("CUSTOMER"))
]


AuthenticatedUser = Annotated[
    dict,
    Depends(get_current_user)
]

OptionalUser = Annotated[
    dict | None,
    Depends(get_optional_user)
]