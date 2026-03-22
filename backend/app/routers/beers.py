from fastapi import APIRouter, Query, HTTPException
from app.database import get_db
from app.models import BeerOut, ScrapeResult

router = APIRouter(tags=["beers"])


@router.get("/beers", response_model=list[BeerOut])
async def get_all_beers(
    beer_type: str | None = Query(None),
    brewery: str | None = Query(None),
    venue_id: int | None = Query(None),
):
    db = await get_db()
    try:
        query = """
            SELECT b.*, v.name as venue_name
            FROM beers b JOIN venues v ON b.venue_id = v.id
            WHERE 1=1
        """
        params: list = []

        if beer_type:
            query += " AND LOWER(b.beer_type) = LOWER(?)"
            params.append(beer_type)
        if brewery:
            query += " AND LOWER(b.brewery) LIKE LOWER(?)"
            params.append(f"%{brewery}%")
        if venue_id:
            query += " AND b.venue_id = ?"
            params.append(venue_id)

        query += " ORDER BY b.beer_type, b.beer_name"

        cursor = await db.execute(query, params)
        rows = await cursor.fetchall()

        return [
            BeerOut(
                id=row["id"],
                venue_id=row["venue_id"],
                venue_name=row["venue_name"],
                beer_name=row["beer_name"],
                beer_type=row["beer_type"],
                brewery=row["brewery"],
                description=row["description"],
                last_scraped=row["last_scraped"],
            )
            for row in rows
        ]
    finally:
        await db.close()


@router.get("/beers/types", response_model=list[str])
async def get_beer_types():
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT DISTINCT beer_type FROM beers WHERE beer_type IS NOT NULL ORDER BY beer_type"
        )
        rows = await cursor.fetchall()
        return [row["beer_type"] for row in rows]
    finally:
        await db.close()


@router.get("/venues/{venue_id}/beers", response_model=list[BeerOut])
async def get_venue_beers(venue_id: int):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM venues WHERE id = ?", (venue_id,)
        )
        if not await cursor.fetchone():
            raise HTTPException(status_code=404, detail="Venue not found")

        beer_cursor = await db.execute(
            """SELECT b.*, v.name as venue_name
               FROM beers b JOIN venues v ON b.venue_id = v.id
               WHERE b.venue_id = ?
               ORDER BY b.beer_type, b.beer_name""",
            (venue_id,),
        )
        rows = await beer_cursor.fetchall()

        return [
            BeerOut(
                id=row["id"],
                venue_id=row["venue_id"],
                venue_name=row["venue_name"],
                beer_name=row["beer_name"],
                beer_type=row["beer_type"],
                brewery=row["brewery"],
                description=row["description"],
                last_scraped=row["last_scraped"],
            )
            for row in rows
        ]
    finally:
        await db.close()
