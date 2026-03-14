from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import create_engine, Column, Integer, String, Boolean, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
import os

# Database setup
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "emails.db")
STATIC_DIR = os.path.join(BASE_DIR, "static")

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Email(Base):
    __tablename__ = "emails"
    id = Column(Integer, primary_key=True, index=True)
    sender_name = Column(String, nullable=False)
    sender_email = Column(String, nullable=False)
    sender_initials = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    ai_summary = Column(Text, nullable=True)
    received_at = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)
    is_urgent = Column(Boolean, default=False)
    is_done = Column(Boolean, default=False)
    tag = Column(String, nullable=True)  # e.g. "meeting", "deadline", "invoice"
    folder = Column(String, default="inbox")  # inbox, sent, drafts, archive, trash

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Email Manager")

# Seed data
SEED_EMAILS = [
    {
        "sender_name": "Jan Novák",
        "sender_email": "jan.novak@firma.sk",
        "sender_initials": "JN",
        "subject": "Urgentný deadline - projekt treba ukončiť do piatka",
        "body": "Dobrý deň Martin,\n\npíšem ti v súvislosti s projektom, ktorý máme ukončiť do tohto piatka. Potrebovali by sme od teba finálne materiály a schválenie posledných zmien.\n\nJe to veľmi urgentné, pretože klient očakáva dodanie v pondelok ráno. Môžeš mi prosím potvrdiť, že to stihneš?\n\nĎakujem,\nJan",
        "ai_summary": "Email obsahuje urgentný deadline do piatka. Potrebné schválenie materiálov pre klienta do pondelka.",
        "received_at": "15. januára 2024 o 14:30",
        "is_read": False,
        "is_urgent": True,
        "is_done": False,
        "tag": "deadline",
        "folder": "inbox",
    },
    {
        "sender_name": "Petra Horáková",
        "sender_email": "petra.horakova@klient.com",
        "sender_initials": "PH",
        "subject": "Pozvánka na stretnutie - Q1 review",
        "body": "Ahoj Martin,\n\nchcela by som ťa pozvať na naše Q1 review stretnutie, ktoré sa koná v piatok 19. januára 2024 o 10:00 v našej konferenčnej miestnosti.\n\nBudeme preberať výsledky za prvý kvartál a plány na Q2. Prosím potvrď svoju účasť.\n\nS pozdravom,\nPetra",
        "ai_summary": "Pozvánka na Q1 review stretnutie v piatok 19.1.2024 o 10:00. Vyžaduje potvrdenie účasti.",
        "received_at": "14. januára 2024 o 09:15",
        "is_read": False,
        "is_urgent": False,
        "is_done": False,
        "tag": "meeting",
        "folder": "inbox",
    },
    {
        "sender_name": "Tomáš Krejčí",
        "sender_email": "t.krejci@supplier.eu",
        "sender_initials": "TK",
        "subject": "Faktúra č. 2024-0089 - splatnosť do 20.1.",
        "body": "Vážený pán Kováč,\n\nv prílohe zasielame faktúru č. 2024-0089 za poskytnuté služby v decembri 2023. Celková suma faktúry je 3 450 EUR bez DPH.\n\nProsíme o úhradu do 20. januára 2024.\n\nV prípade otázok nás kontaktujte.\n\nS pozdravom,\nTomáš Krejčí\nAccounting Department",
        "ai_summary": "Faktúra 2024-0089 za 3 450 EUR bez DPH. Splatnosť 20.1.2024. Príloha obsahuje faktúru.",
        "received_at": "13. januára 2024 o 11:00",
        "is_read": True,
        "is_urgent": True,
        "is_done": False,
        "tag": "invoice",
        "folder": "inbox",
    },
    {
        "sender_name": "Mária Szabó",
        "sender_email": "m.szabo@hr.company.sk",
        "sender_initials": "MS",
        "subject": "Schválenie dovolenky - žiadosť č. DV-2024-003",
        "body": "Dobrý deň,\n\nváša žiadosť o dovolenku v termíne 22.1. - 26.1.2024 bola schválená vedúcim oddelenia.\n\nProsím informujte svojich kolegov a zabezpečte zastupovanie počas vašej neprítomnosti.\n\nPríjemnú dovolenku!\n\nMária Szabó\nHR oddelenie",
        "ai_summary": "Dovolenka schválená na 22.1. – 26.1.2024. Potrebné informovať kolegov a zabezpečiť zastupovanie.",
        "received_at": "12. januára 2024 o 14:45",
        "is_read": True,
        "is_urgent": False,
        "is_done": True,
        "tag": "hr",
        "folder": "inbox",
    },
    {
        "sender_name": "Radovan Blaho",
        "sender_email": "r.blaho@devteam.io",
        "sender_initials": "RB",
        "subject": "Bug report - produkčný server padá každých 6 hodín",
        "body": "Ahoj Martin,\n\nmáme vážny problém na produkčnom serveri. Každých 6 hodín sa server reštartuje, čo spôsobuje výpadky pre zákazníkov.\n\nLogy ukazujú memory leak v module payment-service. Potrebujeme urgentný hotfix.\n\nPrikladám stack trace a monitoring grafy.\n\nRadovan",
        "ai_summary": "Kritický bug: produkčný server padá každých 6h kvôli memory leak v payment-service. Vyžaduje urgentný hotfix.",
        "received_at": "15. januára 2024 o 08:22",
        "is_read": False,
        "is_urgent": True,
        "is_done": False,
        "tag": "technical",
        "folder": "inbox",
    },
    {
        "sender_name": "Linda Tóthová",
        "sender_email": "linda@marketing.agency",
        "sender_initials": "LT",
        "subject": "Návrh kampane na február - review potrebný",
        "body": "Dobrý deň Martin,\n\nposielam ti návrh marketingovej kampane na február. Zahŕňa social media stratégiu, email marketing a PPC reklamu.\n\nBudžet: 8 500 EUR\nCieľová skupina: 25-45 rokov, Slovensko\n\nPotrebujem tvoj feedback do stredy.\n\nS pozdravom,\nLinda",
        "ai_summary": "Návrh februárovej marketingovej kampane – budžet 8 500 EUR. Feedback potrebný do stredy.",
        "received_at": "11. januára 2024 o 16:30",
        "is_read": True,
        "is_urgent": False,
        "is_done": False,
        "tag": "marketing",
        "folder": "inbox",
    },
    {
        "sender_name": "Igor Ferencz",
        "sender_email": "i.ferencz@legal.sk",
        "sender_initials": "IF",
        "subject": "Zmluva so subdodávateľom - potrebný podpis",
        "body": "Vážený pán Kováč,\n\nv prílohe zasielam aktualizovanú zmluvu so subdodávateľom ABC Solutions s.r.o. Zmluva bola upravená podľa vašich požiadaviek.\n\nProsím o podpis a zaslanie späť do 18. januára 2024. Ďakujem.\n\nS úctou,\nIgor Ferencz\nPrávne oddelenie",
        "ai_summary": "Zmluva so subdodávateľom ABC Solutions – vyžaduje podpis do 18.1.2024.",
        "received_at": "10. januára 2024 o 10:00",
        "is_read": True,
        "is_urgent": True,
        "is_done": False,
        "tag": "legal",
        "folder": "inbox",
    },
    {
        "sender_name": "Zuzana Mináčová",
        "sender_email": "zuzana.minacova@partner.com",
        "sender_initials": "ZM",
        "subject": "Výsledky prieskumu spokojnosti zákazníkov",
        "body": "Ahoj Martin,\n\nposielam výsledky nášho kvartálneho prieskumu spokojnosti. Celková spokojnosť dosiahla 87% - čo je nárast o 4% oproti Q3.\n\nNajvyššie hodnotené oblasti: rýchlosť dodávky a kvalita produktov.\nOblasť na zlepšenie: zákaznícky servis.\n\nPlný report nájdeš v prílohe.\n\nZuzana",
        "ai_summary": "Zákaznícka spokojnosť 87% (+4% vs Q3). Silné stránky: dodávka a kvalita. Slabšia oblasť: zákaznícky servis.",
        "received_at": "09. januára 2024 o 13:20",
        "is_read": True,
        "is_urgent": False,
        "is_done": True,
        "tag": "report",
        "folder": "inbox",
    },
    {
        "sender_name": "Boris Varga",
        "sender_email": "b.varga@it-support.net",
        "sender_initials": "BV",
        "subject": "Upgrade servera naplánovaný na víkend",
        "body": "Dobrý deň,\n\ninformujeme vás, že v sobotu 20. januára 2024 od 22:00 do nedele 21. januára 2024 do 06:00 prebehne plánovaný upgrade serverovej infraštruktúry.\n\nPočas tejto doby bude systém nedostupný. Prosíme zabezpečiť, aby neboli spustené žiadne kritické procesy.\n\nĎakujeme za porozumenie,\nIT Support",
        "ai_summary": "Plánovaný výpadok systému: sobota 20.1. 22:00 – nedeľa 21.1. 06:00. Treba zabezpečiť nespustenie kritických procesov.",
        "received_at": "08. januára 2024 o 09:00",
        "is_read": True,
        "is_urgent": False,
        "is_done": False,
        "tag": "technical",
        "folder": "inbox",
    },
    {
        "sender_name": "Eva Krajčíová",
        "sender_email": "e.krajciova@newclient.com",
        "sender_initials": "EK",
        "subject": "Záujem o spoluprácu - potenciálne partnerstvo",
        "body": "Vážený pán Kováč,\n\nnaša spoločnosť NewClient s.r.o. má záujem o dlhodobú spoluprácu vo vašej oblasti expertízy.\n\nObrat našej spoločnosti je 2,5 mil. EUR ročne a hľadáme spoľahlivého partnera pre digitálnu transformáciu.\n\nMohli by sme sa stretnúť na kafe a prediskutovať možnosti?\n\nS pozdravom,\nEva Krajčíová\nCEO, NewClient s.r.o.",
        "ai_summary": "Potenciálny nový klient (obrat 2,5M EUR) hľadá partnera pre digitálnu transformáciu. Záujem o stretnutie.",
        "received_at": "07. januára 2024 o 15:45",
        "is_read": False,
        "is_urgent": False,
        "is_done": False,
        "tag": "opportunity",
        "folder": "inbox",
    },
]

def seed_database():
    db = SessionLocal()
    count = db.query(Email).count()
    if count == 0:
        for data in SEED_EMAILS:
            email = Email(**data)
            db.add(email)
        db.commit()
    db.close()

seed_database()

# Pydantic models
class EmailUpdate(BaseModel):
    is_read: Optional[bool] = None
    is_done: Optional[bool] = None
    folder: Optional[str] = None

class EmailOut(BaseModel):
    id: int
    sender_name: str
    sender_email: str
    sender_initials: str
    subject: str
    body: str
    ai_summary: Optional[str]
    received_at: str
    is_read: bool
    is_urgent: bool
    is_done: bool
    tag: Optional[str]
    folder: str

    class Config:
        from_attributes = True

# Routes
@app.get("/api/emails", response_model=List[EmailOut])
def get_emails(folder: str = "inbox"):
    db = SessionLocal()
    emails = db.query(Email).filter(Email.folder == folder).all()
    db.close()
    return emails

@app.get("/api/emails/{email_id}", response_model=EmailOut)
def get_email(email_id: int):
    db = SessionLocal()
    email = db.query(Email).filter(Email.id == email_id).first()
    db.close()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    return email

@app.patch("/api/emails/{email_id}", response_model=EmailOut)
def update_email(email_id: int, update: EmailUpdate):
    db = SessionLocal()
    email = db.query(Email).filter(Email.id == email_id).first()
    if not email:
        db.close()
        raise HTTPException(status_code=404, detail="Email not found")
    if update.is_read is not None:
        email.is_read = update.is_read
    if update.is_done is not None:
        email.is_done = update.is_done
    if update.folder is not None:
        email.folder = update.folder
    db.commit()
    db.refresh(email)
    db.close()
    return email

@app.get("/api/stats")
def get_stats():
    db = SessionLocal()
    total = db.query(Email).filter(Email.folder == "inbox").count()
    unread = db.query(Email).filter(Email.folder == "inbox", Email.is_read == False).count()
    urgent = db.query(Email).filter(Email.folder == "inbox", Email.is_urgent == True).count()
    done = db.query(Email).filter(Email.is_done == True).count()
    db.close()
    return {"total": total, "unread": unread, "urgent": urgent, "done": done}

# Serve static files
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
