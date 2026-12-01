from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.exc import IntegrityError
from pwdlib import PasswordHash
from streamlit import user

from services.weather import Weather
from database.database import Base, engine, SessionLocal
from database.models import User

app = FastAPI()
app.add_middleware(
    SessionMiddleware,
    secret_key="your-secret-key-change-this"
)

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

Base.metadata.create_all(bind=engine)
password_hash = PasswordHash.recommended()


@app.get("/")
async def home(request: Request, city: str = "Warsaw"):
    if "user_id" not in request.session:
        return RedirectResponse("/login", status_code=303)
    weather = await Weather(city).get_weather()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"weather": weather, "city": city}
    )

@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={}
    )

@app.post("/register")
def register_page(request: Request, username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    hashed_password = password_hash.hash(password)
    new_user = User(username=username, password=password)

    try:
        existing_user = db.query(User).filter(
            User.username == username
        ).first()

        if existing_user:
            return templates.TemplateResponse(
                request=request,
                name="register.html",
                context={"error": "Такой логин уже занят"}
            )

        user = User(
            username=username,
            password=password_hash.hash(password)
        )

        db.add(user)
        db.commit()

        request.session["user_id"] = user.id

        return RedirectResponse("/", status_code=303)
    except IntegrityError:
        db.rollback()
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Такой логин уже занят"}
        )
    finally:
        db.close()

@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={}
    )

@app.post("/login")
def login_page(request: Request, username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.username == username
        ).first()

        if not user or not password_hash.verify(password, user.password):
            return templates.TemplateResponse(
                request=request,
                name="login.html",
                context={"error": "Неверный логин или пароль"}
            )

        request.session["user_id"] = user.id

        return RedirectResponse("/", status_code=303)
    finally:
        db.close()

@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)