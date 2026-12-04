from pydantic import BaseModel


class DonationLink(BaseModel):
    platform: str
    label: str
    description: str
    url: str
