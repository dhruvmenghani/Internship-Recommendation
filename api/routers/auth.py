from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from jose import jwt, JWTError
import datetime
from ..core import schemas, security
from ..db import crud, database

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    """
    Dependency to get the current authenticated user from JWT token.
    Can be used in other endpoints that require authentication.
    """
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(
            token, security.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = crud.get_user(db, username=username)
    if user is None:
        raise credentials_exception
    
    return user


@router.post("/register", response_model=schemas.UserOut)
def register(user: schemas.UserIn, db: Session = Depends(database.get_db)):
    db_user = crud.get_user(db, user.username)
    if db_user:
        raise HTTPException(
            status_code=400,
            detail="Username already registered",
        )
    return crud.create_user(db=db, username=user.username, password=user.password)


@router.post("/token", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(database.get_db),
):
    user = crud.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token_expires = datetime.timedelta(
        minutes=security.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    access_token = security.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    # Return token and token type to match schemas.Token (access_token, token_type)
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/users/me", response_model=schemas.UserOut)
def read_users_me(current_user = Depends(get_current_user)):
    """Get current user's profile information."""
    # Parse stored JSON data for response
    preferred_sectors = None
    if current_user.preferred_sectors:
        import json
        try:
            preferred_sectors = json.loads(current_user.preferred_sectors)
        except (json.JSONDecodeError, TypeError):
            preferred_sectors = None
    
    return schemas.UserOut(
        username=current_user.username,
        resume_filename=current_user.resume_filename,
        name=current_user.name,
        state=current_user.state,
        preferred_sectors=preferred_sectors,
        work_mode_preference=current_user.work_mode_preference,
        stipend_expectation=current_user.stipend_expectation,
        support_language=current_user.support_language,
        resume_upload_date=current_user.resume_upload_date,
        profile_updated_date=current_user.profile_updated_date
    )
