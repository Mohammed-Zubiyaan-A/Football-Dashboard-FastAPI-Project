import requests
import os
from dotenv import load_dotenv
from sqlmodel import SQLModel, Field, Session, create_engine, select
from fastapi import FastAPI, Depends, HTTPException


load_dotenv()
API_KEY = os.getenv("football_api")

app = FastAPI()
engine = create_engine("sqlite:///dashboard.db")

class Team(SQLModel, table= True):
    id: int | None= Field(default= None, primary_key= True)
    api_football_id: int
    name: str
    country: str
    founded: int
    logo_url: str
    venue_name: str
    venue_city: str
    venue_capacity: int

def get_session():
    with Session(engine) as session:
        yield session

def fetch_team_data(team_name: str):
    url = "https://v3.football.api-sports.io/teams"
    Headers = {"x-apisports-key": API_KEY }
    Params = {"name": team_name}
    response = requests.get(url, headers= Headers, params= Params)
    return response.json()

def build_team_object(data: dict) -> Team:
    team_info = data["response"][0]["team"]
    venue_info = data["response"][0]["venue"]
    return Team(
        api_football_id= team_info['id'],
        name= team_info['name'],
        country= team_info['country'],
        founded= team_info['founded'],
        logo_url= team_info['logo'],
        venue_name= venue_info['name'],
        venue_city= venue_info['city'],
        venue_capacity= venue_info['capacity']
    )

@app.on_event("startup")
def on_startup():
    SQLModel.metadata.create_all(engine)

@app.post("/teams/sync/{team_name}", response_model= Team)
def sync_team(team_name: str, session: Session = Depends(get_session)):
    data = fetch_team_data(team_name)
    if not data["response"]:
        raise HTTPException(status_code= 404, detail= f"Team {team_name} not found")
    team = build_team_object(data)
    session.add(team)
    session.commit()
    session.refresh(team)
    return team

@app.get("/teams", response_model= list[Team])
def get_teams(session: Session = Depends(get_session)):
    return session.exec(select(Team)).all()
