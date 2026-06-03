"""
NestShift Synthetic Backend
Mimics the real NestShift OS Pi API for demo/development.
"""

import json
import random
import asyncio
import secrets
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from data_generator import SyntheticHome, PROFILES

# ── In-Memory State ──────────────────────────────────────────

active_homes: Dict[str, SyntheticHome] = {}
pairing_codes: Dict[str, str] = {}  # code -> profile_key
tokens: Dict[str, dict] = {}  # token -> {profile, hub_id}

# Generate initial pairing codes
for profile_key in PROFILES.keys():
    code = f"NS-{secrets.token_hex(3).upper()}"
    pairing_codes[code] = profile_key

# ── Models ───────────────────────────────────────────────────

class PairRequest(BaseModel):
    pairing_code: str

class AuthToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
    hub_id: str

# ── Lifespan ─────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    for profile_key in PROFILES.keys():
        active_homes[profile_key] = SyntheticHome(profile_key=profile_key, speed_multiplier=60.0)
    print(f"[Synthetic Backend] Started with profiles: {list(PROFILES.keys())}")
    print(f"[Synthetic Backend] Pairing codes: {list(pairing_codes.keys())}")
    yield
    # Shutdown
    active_homes.clear()

# ── App ──────────────────────────────────────────────────────

app = FastAPI(
    title="NestShift Synthetic Backend",
    description="Realistic smart home data generator for demos",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Demo only — restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Health ───────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "service": "nestshift-synthetic", "profiles": list(PROFILES.keys())}

# ── Auth / Pairing ───────────────────────────────────────────

@app.post("/pair")
async def pair_device(req: PairRequest):
    """Pair a device using a pairing code."""
    code = req.pairing_code.strip().upper()
    
    if code not in pairing_codes:
        raise HTTPException(status_code=400, detail="Invalid pairing code")
    
    profile_key = pairing_codes[code]
    hub_id = f"hub-{profile_key}-{secrets.token_hex(4)}"
    token = secrets.token_urlsafe(32)
    
    tokens[token] = {
        "profile": profile_key,
        "hub_id": hub_id,
        "code": code,
    }
    
    return {
        "token": token,
        "hub_id": hub_id,
        "profile": profile_key,
        "message": "Successfully paired"
    }

@app.get("/auth/status")
async def auth_status(token: Optional[str] = None):
    if not token or token not in tokens:
        raise HTTPException(status_code=401, detail="Invalid token")
    return {"authenticated": True, "hub_id": tokens[token]["hub_id"]}

# ── Data Endpoints ───────────────────────────────────────────

def _get_home(token: Optional[str] = None) -> SyntheticHome:
    """Get the appropriate synthetic home for this request."""
    if token and token in tokens:
        profile = tokens[token]["profile"]
        return active_homes.get(profile, list(active_homes.values())[0])
    # Default to family if no token
    return active_homes.get("family", list(active_homes.values())[0])

@app.get("/overview")
async def get_overview(token: Optional[str] = None):
    home = _get_home(token)
    return home.get_overview()

@app.get("/brain/status")
async def get_brain_status(token: Optional[str] = None):
    home = _get_home(token)
    return home._generate_brain()

@app.get("/energy")
async def get_energy(token: Optional[str] = None):
    home = _get_home(token)
    return home._generate_energy()

@app.get("/devices")
async def get_devices(token: Optional[str] = None):
    home = _get_home(token)
    return {
        "total": len(home.device_states),
        "online": sum(1 for d in home.device_states.values() if d.get("state") in ["on", "active", "locked"]),
        "offline": sum(1 for d in home.device_states.values() if d.get("state") in ["off", "inactive"]),
        "deviceList": list(home.device_states.values())
    }

@app.get("/sensors")
async def get_sensors(token: Optional[str] = None):
    home = _get_home(token)
    return home._generate_sensors()

@app.get("/safety")
async def get_safety(token: Optional[str] = None):
    home = _get_home(token)
    return home._generate_safety()

@app.get("/config")
async def get_config(token: Optional[str] = None):
    """Return hardware config for the paired profile."""
    home = _get_home(token)
    return {
        "profile": home.profile.name,
        "rooms": home.profile.rooms,
        "hvac_setpoint": home.profile.hvac_setpoint,
        "base_watts": home.profile.base_watts,
    }

# ── Device Control ───────────────────────────────────────────

class DeviceControl(BaseModel):
    state: str

@app.post("/devices/{device_id}/toggle")
async def toggle_device(device_id: str, token: Optional[str] = None):
    home = _get_home(token)
    if device_id not in home.device_states:
        raise HTTPException(status_code=404, detail="Device not found")
    
    current = home.device_states[device_id]["state"]
    new_state = "off" if current in ["on", "active"] else "on"
    home.device_states[device_id]["state"] = new_state
    
    return {"id": device_id, "state": new_state, "success": True}

# ── WebSocket ────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    token = None
    
    try:
        while True:
            # Check for auth message
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=0.5)
                data = json.loads(msg)
                if data.get("type") == "auth":
                    token = data.get("token")
                    await websocket.send_json({"type": "auth_success", "hub_id": tokens.get(token, {}).get("hub_id")})
                continue
            except asyncio.TimeoutError:
                pass
            except Exception:
                continue
            
            # Broadcast current state
            home = _get_home(token)
            all_data = home.get_all_data()
            
            await websocket.send_json({
                "type": "state_update",
                "timestamp": home.simulated_time.isoformat(),
                "data": all_data
            })
            
            await asyncio.sleep(2.0)  # Update every 2 seconds
            
    except WebSocketDisconnect:
        print("[WS] Client disconnected")
    except Exception as e:
        print(f"[WS] Error: {e}")

# ── Run ──────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
