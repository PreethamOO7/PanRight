
from collections import Counter

from app.schemas.production_risk import (
    ProductionMetrics,
    ProductionDaysEstimate,
    ProductionRiskResult,
    SceneProductionRisk,
)


# Initial assumptions. Keep these configurable and calibrate with producers.
BASE_PAGES_PER_SHOOT_DAY = 3.0
COMPLEXITY_DAY_BUFFER = {
    "Night shoot": 0.10,
    "Crowd": 0.25,
    "VFX": 0.25,
    "Stunts": 0.50,
    "Fight": 0.50,
    "Song": 0.50,
    "Water": 0.25,
    "Rain": 0.25,
    "Animals": 0.25,
    "Vehicles": 0.10,
}

DRIVER_RISK_POINTS = {
    "Night shoot": 0.5,
    "Crowd": 1.0,
    "VFX": 1.0,
    "Stunts": 1.5,
    "Fight": 1.0,
    "Song": 1.0,
    "Water": 0.75,
    "Rain": 0.75,
    "Animals": 0.75,
    "Vehicles": 0.5,
}
# COMPLEXITY_DAY_BUFFER = {
#     "Night shoot": 0.10,
#     "Crowd": 0.25,
#     "VFX": 0.25,
#     "Stunts": 0.50,
#     "Song": 0.50,
#     "Water": 0.25,
#     "Rain": 0.25,
#     "Animals": 0.25,
#     "Vehicles": 0.10,
# }

# DRIVER_RISK_POINTS = {
#     "Night shoot": 0.5,
#     "Crowd": 1.0,
#     "VFX": 1.0,
#     "Stunts": 1.5,
#     "Song": 1.0,
#     "Water": 0.75,
#     "Rain": 0.75,
#     "Animals": 0.75,
#     "Vehicles": 0.5,
# }

CALCULATION_VERSION = "production-risk-v1"


def get_scene_page(scene):
    return scene.screenplay_page_start or scene.source_page_start


def get_scene_length_pages(scene):
    if scene.length_eighths is not None:
        return scene.length_eighths / 8

    return None


def get_scene_drivers(scene):
    drivers = []

    if scene.time_of_day == "NIGHT":
        drivers.append("Night shoot")

    if scene.elements.crowd:
        drivers.append("Crowd")

    if scene.elements.vfx:
        drivers.append("VFX")

    if scene.elements.stunts:
        drivers.append("Stunts")

    if scene.elements.fight:
        drivers.append("Fight")

    if scene.elements.song:
        drivers.append("Song")

    if scene.elements.water:
        drivers.append("Water")

    if scene.elements.rain:
        drivers.append("Rain")

    if scene.elements.animals:
        drivers.append("Animals")

    if scene.elements.vehicles:
        drivers.append("Vehicles")

    return drivers


def calculate_production_metrics(scenes):
    locations = {
        scene.location_name.strip().lower()
        for scene in scenes
        if scene.location_name and scene.location_name.strip()
    }

    return ProductionMetrics(
        total_scenes=len(scenes),
        unique_locations=len(locations),

        night_scenes=sum(
            scene.time_of_day == "NIGHT" for scene in scenes
        ),
        crowd_scenes=sum(
            scene.elements.crowd for scene in scenes
        ),
        vfx_scenes=sum(
            scene.elements.vfx for scene in scenes
        ),
        stunt_scenes=sum(
            scene.elements.stunts for scene in scenes
        ),
        fight_scenes=sum(
            scene.elements.fight for scene in scenes
        ),
        song_scenes=sum(
            scene.elements.song for scene in scenes
        ),

        vehicle_scenes=sum(
            scene.elements.vehicles for scene in scenes
        ),
        animal_scenes=sum(
            scene.elements.animals for scene in scenes
        ),
        water_scenes=sum(
            scene.elements.water for scene in scenes
        ),
        rain_scenes=sum(
            scene.elements.rain for scene in scenes
        ),
    )


def estimate_production_days(scenes, metrics):
    page_lengths = [
        get_scene_length_pages(scene)
        for scene in scenes
    ]

    known_pages = sum(
        length for length in page_lengths
        if length is not None
    )

    missing_page_scenes = sum(
        length is None for length in page_lengths
    )

    assumptions = []

    if missing_page_scenes:
        # Provisional fallback: assume one page for each scene
        # without page-length information.
        estimated_pages = known_pages + missing_page_scenes
        assumptions.append(
            "One page per scene was assumed where scene length was unavailable."
        )
    else:
        estimated_pages = known_pages

    if estimated_pages == 0:
        estimated_pages = len(scenes)
        assumptions.append(
            "Scene count was used as a fallback page estimate."
        )

    base_days = estimated_pages / BASE_PAGES_PER_SHOOT_DAY

    complexity_days = 0

    for scene in scenes:
        drivers = get_scene_drivers(scene)

        for driver in drivers:
            complexity_days += COMPLEXITY_DAY_BUFFER.get(
                driver, 0
            )

    # Additional allowance for moving between locations.
    location_days = max(
        0,
        metrics.unique_locations - 1
    ) * 0.15

    total_days = base_days + complexity_days + location_days

    minimum_days = max(1, round(total_days * 0.90))
    maximum_days = max(minimum_days, round(total_days * 1.15))

    assumptions.extend([
        f"Base shooting capacity: {BASE_PAGES_PER_SHOOT_DAY} screenplay pages per day.",
        "Complexity buffers are provisional planning assumptions.",
        "Location movement allowance: 0.15 days per additional unique location.",
        "Minimum and maximum estimates apply a provisional -10% and +15% range.",
    ])

    return ProductionDaysEstimate(
        minimum=minimum_days,
        maximum=maximum_days,
        estimation_method="Page-based estimate with provisional complexity buffers",
    ), assumptions


def calculate_scene_risks(scenes):
    scene_risks = []

    for scene in scenes:
        drivers = get_scene_drivers(scene)

        # Fight is reported as a production driver but is not
        # assigned additional points when stunts are already flagged.
        risk_drivers = [
            driver for driver in drivers
        ]

        if not risk_drivers:
            continue

        points = sum(
            DRIVER_RISK_POINTS.get(driver, 0)
            for driver in risk_drivers
        )

        if points >= 2.0:
            severity = "High"
        elif points >= 1.0:
            severity = "Medium"
        else:
            severity = "Low"

        # reasons = {
        #     "Night shoot": "Requires night-shoot scheduling and lighting.",
        #     "Crowd": "Requires crowd coordination and additional logistics.",
        #     "VFX": "Requires visual-effects planning and post-production work.",
        #     "Stunts": "Requires stunt coordination and safety planning.",
        #     "Song": "May require dedicated song-shoot planning.",
        #     "Water": "Requires water-related production arrangements.",
        #     "Rain": "Requires rain effects or weather-continuity planning.",
        #     "Animals": "Requires animal-handling arrangements.",
        #     "Vehicles": "Requires vehicle coordination and logistics.",
        # }

        reasons = {
            "Night shoot": "Requires night-shoot scheduling and lighting.",
            "Crowd": "Requires crowd coordination and additional logistics.",
            "VFX": "Requires visual-effects planning and post-production work.",
            "Stunts": "Requires stunt coordination and safety planning.",
            "Fight": "Requires fight choreography and coordination.",
            "Song": "May require dedicated song-shoot planning.",
            "Water": "Requires water-related production arrangements.",
            "Rain": "Requires rain effects or weather-continuity planning.",
            "Animals": "Requires animal-handling arrangements.",
            "Vehicles": "Requires vehicle coordination and logistics.",
        }

        reason = " ".join(
            reasons[driver]
            for driver in risk_drivers
        )

        scene_risks.append(
            SceneProductionRisk(
                scene_number=scene.scene_number,
                page=get_scene_page(scene),
                severity=severity,
                drivers=risk_drivers,
                reason=reason,
            )
        )

    severity_order = {
        "High": 3,
        "Medium": 2,
        "Low": 1,
    }

    scene_risks.sort(
        key=lambda item: (
            severity_order[item.severity],
            len(item.drivers),
        ),
        reverse=True,
    )

    return scene_risks


def calculate_overall_risk(metrics, scenes):
    total_scenes = max(metrics.total_scenes, 1)

    weighted_scene_points = sum(
        sum(
            DRIVER_RISK_POINTS.get(driver, 0)
            for driver in get_scene_drivers(scene)
            if driver != "Fight"
        )
        for scene in scenes
    )

    scene_risk = weighted_scene_points / total_scenes

    location_risk = min(
        metrics.unique_locations / 20,
        1
    )

    risk_score = min(
        10,
        round((scene_risk * 2) + (location_risk * 2), 2)
    )

    if risk_score >= 6:
        risk_level = "High"
    elif risk_score >= 3:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    production_score = round(10 - risk_score, 2)

    return risk_score, production_score, risk_level


def calculate_production_risk(script_id, extraction):
    scenes = extraction.scenes

    if not scenes:
        raise ValueError("No scene facts found.")

    metrics = calculate_production_metrics(scenes)

    days, assumptions = estimate_production_days(
        scenes,
        metrics,
    )

    scene_risks = calculate_scene_risks(scenes)

    risk_score, production_score, risk_level = (
        calculate_overall_risk(metrics, scenes)
    )

    return ProductionRiskResult(
        script_id=script_id,
        risk_score=risk_score,
        production_score=production_score,
        risk_level=risk_level,
        estimated_production_days=days,
        production_metrics=metrics,
        top_cost_driver_scenes=scene_risks[:5],
        assumptions=assumptions,
    )
