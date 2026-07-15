from typing import List

from fastapi import APIRouter, HTTPException, Depends

from core.db import db
from core.deps import current_user
from models.schemas import CarRecord
from badges import BADGES, evaluate_badges

router = APIRouter()


@router.post("/garage/{record_id}/collect")
async def collect_record(record_id: str, user: dict = Depends(current_user)):
    doc = await db.car_records.find_one(
        {"id": record_id, "user_id": user["user_id"]}, {"_id": 0}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")

    if not doc.get("collected"):
        await db.car_records.update_one(
            {"id": record_id, "user_id": user["user_id"]}, {"$set": {"collected": True}}
        )
        doc["collected"] = True

    # Recompute badges over the user's collected records and detect new ones.
    records = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}},
        {"_id": 0, "make": 1, "model": 1, "vehicle_type": 1},
    ).to_list(1000)
    earned = evaluate_badges(records)
    previous = set(user.get("earned_badges", []))
    new_ids = earned - previous
    if earned != previous:
        await db.users.update_one(
            {"user_id": user["user_id"]}, {"$set": {"earned_badges": sorted(earned)}}
        )
    new_badges = [b for b in BADGES if b["id"] in new_ids]

    return {"record": doc, "new_badges": new_badges}


@router.get("/garage", response_model=List[CarRecord])
async def get_garage(user: dict = Depends(current_user)):
    docs = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}}, {"_id": 0}
    ).sort("created_at", -1).to_list(500)
    return docs


@router.get("/garage/{record_id}", response_model=CarRecord)
async def get_record(record_id: str, user: dict = Depends(current_user)):
    doc = await db.car_records.find_one({"id": record_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    return doc


@router.delete("/garage/{record_id}")
async def delete_record(record_id: str, user: dict = Depends(current_user)):
    res = await db.car_records.delete_one({"id": record_id, "user_id": user["user_id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
    # Recompute badges after deletion.
    records = await db.car_records.find(
        {"user_id": user["user_id"], "collected": {"$ne": False}},
        {"_id": 0, "make": 1, "model": 1, "vehicle_type": 1},
    ).to_list(1000)
    await db.users.update_one(
        {"user_id": user["user_id"]}, {"$set": {"earned_badges": sorted(evaluate_badges(records))}}
    )
    return {"deleted": True}
