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

class Player(SQLModel, table= True):
    id: int | None = Field(default= None, primary_key= True)
    api_football_id: int
    name: str
    age: int
    nationality: str
    photo_url: str
    position: str
    team_id: int = Field(foreign_key= "team.id")
    appearances: int
    goals: int
    assists: int

class Fixture(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    api_football_id: int
    date: str
    status: str
    league: str
    venue: str | None = None
    home_team_name: str
    home_team_logo: str
    away_team_name: str
    away_team_logo: str
    home_goals: int | None = None
    away_goals: int | None = None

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


def fetch_player_data(team_id: int, season: int = 2024):
    url = "https://v3.football.api-sports.io/players"
    Headers = {"x-apisports-key": API_KEY }
    Params = {"team": team_id, "season": season}
    response = requests.get(url, headers= Headers, params= Params)
    return response.json()

def build_player_object(player_data: dict, team_id: int) -> Player:
    info = player_data["player"]
    stats = player_data["statistics"][0]
    return Player(
        api_football_id= info["id"],
        name= info["name"],
        age= info["age"],
        nationality= info['nationality'],
        photo_url= info['photo'],
        position= stats['games']['position'],
        team_id= team_id,
        appearances= stats['games']['appearences'] or 0,
        goals= stats['goals']['total'] or 0,
        assists= stats['goals']['assists'] or 0

    )

@app.post("/players/sync/{team_id}", response_model= list[Player])
def sync_players(team_id: int, session: Session = Depends(get_session)):
    team = session.exec(select(Team).where(Team.api_football_id == team_id)).first()
    if not team:
        raise HTTPException(status_code= 404, detail= "Team not synced yet - sync the team first")
    data = fetch_player_data(team_id)
    if not data['response']:
        raise HTTPException(status_code= 404, detail= f"No players found for team ID {team_id}")
    players = [build_player_object(player, team.id) for player in data['response']]
    session.add_all(players)
    session.commit()
    return players

@app.get("/players", response_model= list[Player])
def get_players(session: Session = Depends(get_session)):
    return session.exec(select(Player)).all()

def fetch_fixtures_data(team_id: int, season: int = 2024):
    url = "https://v3.football.api-sports.io/fixtures"
    headers = {"x-apisports-key": API_KEY}
    params = {"team": team_id, "season": season}
    response = requests.get(url, headers=headers, params=params)
    return response.json()

def build_fixture_object(fixture_data: dict) -> Fixture:
    venue_info = fixture_data["fixture"].get("venue")
    venue_name = venue_info.get("name") if venue_info else None
    
    return Fixture(
        api_football_id=fixture_data["fixture"]["id"],
        date=fixture_data["fixture"]["date"],
        status=fixture_data["fixture"]["status"]["short"],
        league=fixture_data["league"]["name"],
        venue=venue_name,
        home_team_name=fixture_data["teams"]["home"]["name"],
        home_team_logo=fixture_data["teams"]["home"]["logo"],
        away_team_name=fixture_data["teams"]["away"]["name"],
        away_team_logo=fixture_data["teams"]["away"]["logo"],
        home_goals=fixture_data["goals"]["home"],
        away_goals=fixture_data["goals"]["away"]
    )
@app.post("/fixtures/sync/{team_id}", response_model=list[Fixture])
def sync_fixtures(team_id: int, session: Session = Depends(get_session)):
    data = fetch_fixtures_data(team_id)
    if not data['response']:
        raise HTTPException(status_code=404, detail=f"No fixtures found for team ID {team_id}")
    
    fixtures = [build_fixture_object(fixture) for fixture in data['response']]
    session.add_all(fixtures)
    session.commit()
    return fixtures

@app.get("/fixtures", response_model= list[Fixture])
def get_fixtures(session: Session = Depends(get_session)):
    return session.exec(select(Fixture)).all()