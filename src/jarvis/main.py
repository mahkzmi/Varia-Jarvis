from jarvis.api import create_app
from jarvis.weather.workflow import assess_farm_day

app = create_app(weather_assessor=assess_farm_day)
