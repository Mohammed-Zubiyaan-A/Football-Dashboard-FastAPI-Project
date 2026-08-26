import requests
import os
from dotenv import load_dotenv
from sqlmodel import SQLModel, Field


load_dotenv()
API_KEY = os.getenv("football_api")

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

def fetch_team_data(team_name: str):
    url = "https://v3.football.api-sports.io/teams"
    Headers = {"x-apisports-key": API_KEY }
    Params = {"name": team_name}
    response = requests.get(url, headers= Headers, params= Params)
    return response.json()


data = fetch_team_data("Al-Nassr")
team_info = data["response"][0]["team"]
venue_info = data["response"][0]["venue"]
print(team_info["name"], team_info["country"], venue_info["name"])
