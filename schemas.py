from pydantic import BaseModel

class ZoneBase(BaseModel):
    name: str
    district_code: str
    population_gen_z: int
    avg_income_dkk: float
    waste_supply_score: float
    market_gap_score: float


class ZoneOut(ZoneBase):
    """Zona restituita dall'API con il CPI ricalcolato al volo.

    Estende `ZoneBase` con il punteggio Demographics (calcolato dallo seed
    script, mai con fallback sul CPI memorizzato, vedi D-016) e con i campi
    calcolati dall'endpoint `/zones` (`cpi_score`, profilo business usato).
    """
    demographics_score: float
    cpi_score: float
    business_profile_used: str
    business_profile_label: str