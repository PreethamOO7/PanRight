
import hashlib
import math
import re
from datetime import datetime, timezone

from app.schemas.fingerprint import (
    SceneReference,
    ScriptFingerprintMetrics,
)


CALCULATION_VERSION = "fingerprint-v1"


def normalize_name(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def get_scene_page(scene) -> float | None:
    page = scene.screenplay_page_start or scene.source_page_start

    if page is None:
        return None

    return float(page)


def get_scene_end_eighths(scene) -> float | None:
    page = get_scene_page(scene)

    if page is None or scene.length_eighths is None:
        return None

    return (page * 8) + scene.length_eighths


def calculate_fingerprint(extraction):
    scenes = extraction.scenes

    if not scenes:
        raise ValueError("No scenes found in scene facts.")

    protagonist = (
        normalize_name(extraction.protagonist_name)
        if extraction.protagonist_name
        else None
    )

    # Hero entry
    hero_entry = None

    if protagonist:
        for scene in scenes:
            names = {
                normalize_name(character.name)
                for character in scene.characters
            }

            if scene.hero_present is True or protagonist in names:
                hero_entry = SceneReference(
                    scene_number=scene.scene_number,
                    page=get_scene_page(scene),
                )
                break

    # Total screenplay length, where page data is available
    scene_end_positions = [
        get_scene_end_eighths(scene)
        for scene in scenes
    ]

    valid_end_positions = [
        position for position in scene_end_positions
        if position is not None
    ]

    total_eighths = (
        max(valid_end_positions)
        if valid_end_positions
        else None
    )

    # Estimate interval point at the screenplay midpoint
    interval_point = None
    interval_method = "unavailable"

    if total_eighths:
        midpoint = total_eighths / 2

        for scene in scenes:
            start_page = get_scene_page(scene)

            if start_page is None:
                continue

            start_eighths = start_page * 8
            end_eighths = get_scene_end_eighths(scene)

            if end_eighths is None:
                end_eighths = start_eighths

            if start_eighths <= midpoint <= end_eighths:
                interval_point = SceneReference(
                    scene_number=scene.scene_number,
                    page=round(midpoint / 8, 2),
                )
                break

        interval_method = "screenplay_midpoint_estimate"

    # Climax start: only use an explicit scene-heading marker
    climax_start = None

    for scene in scenes:
        if "climax" in scene.scene_heading.lower():
            climax_start = SceneReference(
                scene_number=scene.scene_number,
                page=get_scene_page(scene),
            )
            break

    # Songs and fights
    song_scenes = [
        scene for scene in scenes
        if scene.elements.song
    ]

    fight_scenes = [
        scene for scene in scenes
        if scene.elements.fight
    ]

    # Unique locations
    locations = {
        normalize_name(scene.location_name)
        for scene in scenes
        if scene.location_name and scene.location_name.strip()
    }

    # Night scenes
    night_scenes = [
        scene for scene in scenes
        if scene.time_of_day == "NIGHT"
    ]

    night_share = (
        (len(night_scenes) / len(scenes)) * 100
    )

    # VFX or crowd scenes (count a scene only once)
    vfx_crowd_scenes = [
        scene for scene in scenes
        if scene.elements.vfx or scene.elements.crowd
    ]

    # Unique speaking characters
    speaking_characters = {}

    for scene in scenes:
        for character in scene.characters:
            if character.speaking_line_count > 0:
                key = normalize_name(character.name)
                speaking_characters[key] = character.name

    # Estimated runtime: approximately one minute per screenplay page.
    # This is only populated when page-length information is available.
    estimated_runtime = (
        math.ceil(total_eighths / 8)
        if total_eighths
        else None
    )

    return ScriptFingerprintMetrics(
        total_scenes=len(scenes),

        hero_entry=hero_entry,

        interval_point_estimate=interval_point,
        interval_estimation_method=interval_method,

        climax_start=climax_start,

        song_count=len(song_scenes),
        song_scene_numbers=[
            scene.scene_number for scene in song_scenes
        ],

        fight_count=len(fight_scenes),
        fight_scene_numbers=[
            scene.scene_number for scene in fight_scenes
        ],

        location_count=len(locations),

        night_scene_count=len(night_scenes),
        night_scene_share_percent=round(night_share, 2),

        vfx_crowd_scene_count=len(vfx_crowd_scenes),
        vfx_crowd_scene_numbers=[
            scene.scene_number for scene in vfx_crowd_scenes
        ],

        speaking_character_count=len(speaking_characters),
        speaking_characters=sorted(
            speaking_characters.values(),
            key=str.lower,
        ),

        estimated_runtime_minutes=estimated_runtime,
    )


def calculate_source_hash(data: dict) -> str:
    import json

    content = json.dumps(
        data,
        sort_keys=True,
        ensure_ascii=False,
    )

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def get_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()
