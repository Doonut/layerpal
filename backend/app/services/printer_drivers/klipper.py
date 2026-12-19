"""The Klipper driver: Moonraker's API, for the Elegoo OrangeStorm Giga and other Klipper printers.

The connection, files and camera are in ``klipper_local``. Moonraker doesn't
report a serial number or a model: the add-printer form only needs the
address, the stored id is read from the printer (see
``klipper_local.printer_id_from_system_info``), and the model is picked from
the list or typed in. ``access_code`` is an optional Moonraker API key.
"""

from __future__ import annotations

from typing import Any

from backend.app.services import klipper_local
from backend.app.services.printer_drivers.base import (
    CameraSource,
    ConnectionSettings,
    PrinterCallbacks,
    PrinterCapabilities,
    PrinterDriver,
    PrinterFiles,
)
from backend.app.services.printer_drivers.registry import DriverSpec, register_driver

VENDOR = "klipper"
GIGA = "Elegoo OrangeStorm Giga"
# Models whose light LayerPal knows without asking the printer.
MODELS_WITH_LIGHT = frozenset({GIGA})


def create(settings: ConnectionSettings, callbacks: PrinterCallbacks) -> PrinterDriver:
    return klipper_local.KlipperLocalClient(
        ip_address=settings.ip_address,
        serial_number=settings.serial_number,
        access_code=settings.access_code,
        model=settings.model,
        on_state_change=callbacks.on_state_change,
        on_print_start=callbacks.on_print_start,
        on_print_complete=callbacks.on_print_complete,
        on_layer_change=callbacks.on_layer_change,
        on_print_progress=callbacks.on_print_progress,
        on_bed_temp_update=callbacks.on_bed_temp_update,
    )


async def probe(settings: ConnectionSettings) -> dict[str, Any]:
    return await klipper_local.probe_klipper_connection(settings.ip_address, settings.access_code)


def capabilities(model: str | None, *, has_light: bool | None = None) -> PrinterCapabilities:
    """What a Klipper printer can do from LayerPal.

    The light depends on the printer: the Giga has one (``output_pin
    caselight``); for other models a connected client reports whether its
    objects list has a light pin (``has_light``).
    """
    light = has_light if has_light is not None else (model or "").strip() in MODELS_WITH_LIGHT
    return PrinterCapabilities(
        start_print=True,
        stop_print=True,
        pause_resume=True,
        set_temperatures=True,
        chamber_light=light,
        print_speed=True,
        file_upload=True,
        file_list=True,
        file_download=True,
        file_delete=True,
        file_browse=True,
        camera=True,
    )


def files(settings: ConnectionSettings) -> PrinterFiles:
    return klipper_local.KlipperFiles(settings.ip_address, settings.access_code)


def camera(settings: ConnectionSettings) -> CameraSource | None:
    return klipper_local.klipper_camera_source(settings.ip_address, settings.access_code)


def matches_model(model: str | None) -> bool:
    return (model or "").strip().lower() == GIGA.lower()


SPEC = DriverSpec(
    vendor=VENDOR,
    display_name="Klipper (Moonraker)",
    create=create,
    probe=probe,
    capabilities=capabilities,
    models=(GIGA,),
    other_models=True,
    files=files,
    camera=camera,
    matches_model=matches_model,
    serial_number_required=False,
    access_code_required=False,
    # Moonraker API keys are 32 hex characters.
    access_code_max_length=64,
    address_has_port=True,
    # Bambu Studio has no profiles for Klipper printers; OrcaSlicer does.
    slicer="orcaslicer",
)


def register() -> None:
    register_driver(SPEC)
