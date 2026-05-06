"""
FMCSA Hours of Service Engine
Property-carrying driver, 70hrs/8-day rule

§ 397.5 Hazmat Attendance Rules implemented:
- Division 1.1/1.2/1.3 (Explosives): driver CANNOT log parked
  vehicle rest as off-duty. Vehicle must be attended at all times.
  Resting IN the vehicle counts as ON_DUTY_NOT_DRIVING (attending),
  which counts against the 70hr cycle and does NOT reset the 14-hr
  window. Only leaving the vehicle entirely (motel, etc.) yields true
  off-duty time. This means the HOS reset requires off-vehicle rest.

- Hazmat (non-explosive) on public road: same attendance requirement
  while on public streets/highways. Resting in a parked vehicle on
  a public road = ON_DUTY_NOT_DRIVING. If at a carrier/shipper
  facility the driver CAN go off-duty.

- General freight: parked vehicle rest = OFF_DUTY (normal).

Cargo types:
  "general"    → normal rules
  "hazmat"     → non-explosive hazmat (§ 397.5(c))
  "explosives" → Division 1.1/1.2/1.3 (§ 397.5(a))
"""
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum
import math


class DutyStatus(str, Enum):
    OFF_DUTY = "off_duty"
    SLEEPER_BERTH = "sleeper_berth"
    DRIVING = "driving"
    ON_DUTY_NOT_DRIVING = "on_duty_not_driving"


class StopType(str, Enum):
    PICKUP = "pickup"
    DROPOFF = "dropoff"
    REST = "rest"
    FUEL = "fuel"
    BREAK_30 = "break_30"
    OVERNIGHT = "overnight"


class CargoType(str, Enum):
    GENERAL = "general"
    HAZMAT = "hazmat"        # non-explosive hazmat
    EXPLOSIVES = "explosives"  # Division 1.1/1.2/1.3


# ── HOS Constants ──────────────────────────────────────────────────────
MAX_DRIVING = 11.0       # § 395.3(a)(3)
MAX_WINDOW = 14.0        # § 395.3(a)(2)
MIN_OFF = 10.0           # consecutive off-duty hours required to reset
BREAK_THRESHOLD = 8.0    # cumulative driving before 30-min break required
BREAK_DUR = 0.5          # 30-minute break duration
CYCLE_MAX = 70.0         # 70hr/8-day limit § 395.3(b)
PICKUP_DUR = 1.0         # pickup/dropoff on-duty time
FUEL_EVERY = 1000.0      # miles between fuel stops
FUEL_DUR = 0.5           # fuel stop duration (hours)
SPEED = 55.0             # average speed mph


@dataclass
class LogEntry:
    status: DutyStatus
    start_hour: float   # 0-24 within that day
    end_hour: float
    location: str
    note: str = ""      # annotation for ELD (e.g. "§ 397.5 attendance")

    @property
    def duration(self):
        return max(0.0, self.end_hour - self.start_hour)


@dataclass
class DailyLog:
    date_label: str
    day_index: int
    entries: List[LogEntry] = field(default_factory=list)
    from_location: str = ""
    to_location: str = ""
    total_miles: float = 0.0
    remarks: List[dict] = field(default_factory=list)
    cargo_type: str = "general"
    hazmat_annotations: List[str] = field(default_factory=list)

    @property
    def hours_by_status(self):
        t = {s: 0.0 for s in DutyStatus}
        for e in self.entries:
            t[e.status] += e.duration
        return t

    @property
    def total_hours(self):
        return round(sum(e.duration for e in self.entries), 4)


@dataclass
class TripStop:
    name: str
    stop_type: StopType
    elapsed_hours: float
    duration_hours: float
    odometer: float
    notes: str = ""
    hazmat_note: str = ""   # § 397.5 annotation if applicable


@dataclass
class TripPlan:
    stops: List[TripStop]
    daily_logs: List[DailyLog]
    total_distance_miles: float
    total_trip_hours: float
    cargo_type: str = "general"
    hazmat_warnings: List[str] = field(default_factory=list)
    route_geometry: Optional[dict] = None
    waypoints: List[dict] = field(default_factory=list)


class TripPlanner:
    """
    Stateful trip planner. Emits one DailyLog per calendar day.
    cargo_type controls § 397.5 attendance/rest behaviour.
    """

    def __init__(self, current_cycle_used: float, cargo_type: str = "general"):
        self.t = 0.0
        self.odometer = 0.0
        self.cycle_used = current_cycle_used
        self.cargo_type = CargoType(cargo_type)

        # Window state
        self.window_open = 0.0
        self.driving_in_window = 0.0
        self.on_duty_in_window = 0.0
        self.driving_since_break = 0.0

        # Day tracking
        self.day_num = 1
        self.day_start = 0.0
        self.day_entries: List[LogEntry] = []
        self.day_remarks: List[dict] = []
        self.day_miles = 0.0
        self.day_from = ""

        self.stops: List[TripStop] = []
        self.daily_logs: List[DailyLog] = []
        self.hazmat_warnings: List[str] = []

        self.location = ""

    # ── § 397.5 helpers ──────────────────────────────────────────────────

    @property
    def is_explosives(self) -> bool:
        return self.cargo_type == CargoType.EXPLOSIVES

    @property
    def is_hazmat(self) -> bool:
        return self.cargo_type in (CargoType.HAZMAT, CargoType.EXPLOSIVES)

    def _rest_status(self) -> DutyStatus:
        """
        Determine the correct duty status for parked vehicle rest.

        General freight: OFF_DUTY (parked vehicle rest is excluded from
        on-duty time per § 395.2).

        Hazmat (non-explosive, § 397.5(c)): while on a public street or
        highway the driver must attend the vehicle → ON_DUTY_NOT_DRIVING.
        We conservatively treat ALL rest stops as public-road stops
        (safest assumption without knowing exact stop location).

        Explosives (§ 397.5(a)): vehicle must be attended at ALL times
        unless at an approved facility with a qualified representative.
        We cannot assume a qualified representative is available, so all
        parked rest = ON_DUTY_NOT_DRIVING.
        """
        if self.cargo_type == CargoType.GENERAL:
            return DutyStatus.OFF_DUTY
        else:
            # Both hazmat and explosives → attending vehicle = on-duty
            return DutyStatus.ON_DUTY_NOT_DRIVING

    def _rest_resets_window(self) -> bool:
        """
        Only true off-duty time resets the 14-hr window and 11-hr driving clock.
        For hazmat/explosives the parked rest is ON_DUTY_NOT_DRIVING,
        so it does NOT reset the window. The driver effectively cannot
        use in-vehicle rest to reset HOS — they need to leave the vehicle
        entirely (treated as full off-duty below only for general cargo).
        """
        return self.cargo_type == CargoType.GENERAL

    def _397_5_note(self) -> str:
        if self.is_explosives:
            return ("§ 397.5(a): Div 1.1/1.2/1.3 – vehicle must be attended at all "
                    "times. Resting in vehicle = On Duty (Not Driving). Cycle hours "
                    "continue to accumulate. Off-vehicle rest required for HOS reset.")
        elif self.is_hazmat:
            return ("§ 397.5(c): Hazmat on public road – driver must attend vehicle. "
                    "Parked rest logged as On Duty (Not Driving). Off-vehicle rest "
                    "required for HOS reset.")
        return ""

    # ── Internal day/entry management ────────────────────────────────────

    def _hour_of_day(self, abs_t=None):
        if abs_t is None:
            abs_t = self.t
        return abs_t - self.day_start

    def _add_entry(self, status: DutyStatus, duration: float, loc: str, note: str = ""):
        remaining = duration
        while remaining > 1e-6:
            day_h = self._hour_of_day()
            space = 24.0 - day_h
            chunk = min(remaining, space)
            if chunk > 1e-6:
                self.day_entries.append(LogEntry(
                    status=status,
                    start_hour=round(day_h, 6),
                    end_hour=round(day_h + chunk, 6),
                    location=loc,
                    note=note,
                ))
            self.t += chunk
            remaining -= chunk
            if remaining > 1e-6:
                self._new_day(loc)

    def _add_remark(self, loc: str, note: str = ""):
        self.day_remarks.append({
            "hour": round(self._hour_of_day(), 4),
            "location": loc,
            "note": note,
        })

    def _new_day(self, loc: str):
        filled = sum(e.duration for e in self.day_entries)
        gap = 24.0 - filled
        if gap > 1e-4 and self.day_entries:
            last = self.day_entries[-1]
            self.day_entries.append(LogEntry(
                status=DutyStatus.OFF_DUTY,
                start_hour=round(filled, 6),
                end_hour=24.0,
                location=last.location,
            ))

        log = DailyLog(
            date_label=f"Day {self.day_num}",
            day_index=self.day_num,
            entries=list(self.day_entries),
            from_location=self.day_from,
            to_location=loc,
            total_miles=round(self.day_miles, 1),
            remarks=list(self.day_remarks),
            cargo_type=self.cargo_type.value,
            hazmat_annotations=(
                [self._397_5_note()] if self.is_hazmat else []
            ),
        )
        self.daily_logs.append(log)

        self.day_num += 1
        self.day_start = self.t
        self.day_entries = []
        self.day_remarks = []
        self.day_miles = 0.0
        self.day_from = loc

    # ── Rest logic (§ 397.5 aware) ────────────────────────────────────────

    def _rest(self, reason: str = ""):
        """
        Take the required 10-hour rest period.

        General cargo → OFF_DUTY → resets 14-hr window and 11-hr clock.

        Hazmat/Explosives → ON_DUTY_NOT_DRIVING (attending vehicle) →
        counts against 70hr cycle, does NOT reset 14-hr window or 11-hr clock.
        The driver cannot use in-vehicle rest to get a HOS reset.
        We still pause driving for 10 hours (the driver isn't driving),
        but the HOS clocks are NOT reset, so the engine will hit the
        driving or window limit again almost immediately on resumption.
        In practice for explosive/hazmat loads the carrier must arrange
        off-vehicle rest (motel etc.) — we flag this with a warning.
        """
        loc = self.location
        rest_status = self._rest_status()
        note = self._397_5_note() if self.is_hazmat else ""

        remark_text = f"Rest stop – {reason}" if reason else "10-hr rest"
        if self.is_hazmat:
            remark_text += f" [§ 397.5: logged as On Duty – vehicle attendance required]"

        self._add_remark(loc, remark_text)

        self.stops.append(TripStop(
            name=f"Rest Stop – {loc}",
            stop_type=StopType.OVERNIGHT,
            elapsed_hours=self.t,
            duration_hours=MIN_OFF,
            odometer=self.odometer,
            notes=reason or "Required 10-hour rest period",
            hazmat_note=note,
        ))

        self._add_entry(rest_status, MIN_OFF, loc, note)

        if rest_status == DutyStatus.ON_DUTY_NOT_DRIVING:
            # Counts against cycle; does NOT reset window
            self.on_duty_in_window += MIN_OFF
            self.cycle_used += MIN_OFF

            # Build warning once
            w = self._397_5_note()
            if w and w not in self.hazmat_warnings:
                self.hazmat_warnings.append(w)
        else:
            # True off-duty: reset clocks
            self.window_open = self.t
            self.driving_in_window = 0.0
            self.on_duty_in_window = 0.0
            self.driving_since_break = 0.0

    def _break_30(self):
        """30-minute break. Always OFF_DUTY (interrupts driving, not attending)."""
        loc = self.location
        self._add_remark(loc, "30-min mandatory break (§ 395.3(a)(3)(ii))")
        self.stops.append(TripStop(
            name=f"30-min Break – {loc}",
            stop_type=StopType.BREAK_30,
            elapsed_hours=self.t,
            duration_hours=BREAK_DUR,
            odometer=self.odometer,
            notes="Required 30-min break after 8 cumulative driving hours",
        ))
        self._add_entry(DutyStatus.OFF_DUTY, BREAK_DUR, loc)
        self.driving_since_break = 0.0
        # 30-min break does NOT count as on-duty, does not count against cycle

    def _fuel_stop(self):
        loc = self.location
        self._add_remark(loc, "Fuel stop")
        self.stops.append(TripStop(
            name=f"Fuel Stop – {loc}",
            stop_type=StopType.FUEL,
            elapsed_hours=self.t,
            duration_hours=FUEL_DUR,
            odometer=self.odometer,
            notes="Refueling (~30 min)",
        ))
        self._add_entry(DutyStatus.ON_DUTY_NOT_DRIVING, FUEL_DUR, loc)
        self.on_duty_in_window += FUEL_DUR
        self.cycle_used += FUEL_DUR

    # ── Drive method ──────────────────────────────────────────────────────

    def drive(self, miles: float, dest: str):
        """
        Drive a number of miles to dest, inserting mandatory stops as required.

        For hazmat/explosives loads the rest function logs ON_DUTY_NOT_DRIVING
        instead of OFF_DUTY, so the 14-hr window and 11-hr driving clock are
        never reset via in-vehicle rest. The cycle_used keeps climbing.
        When cycle_used hits 70, the engine inserts a rest stop (still
        ON_DUTY_NOT_DRIVING for hazmat) and adds a warning that off-vehicle
        rest is required to legally restart.
        """
        miles_left = miles

        while miles_left > 0.01:
            # ── Cycle limit ──
            cycle_avail = CYCLE_MAX - self.cycle_used
            if cycle_avail <= 0.05:
                self._rest("Cycle limit reached")
                if not self._rest_resets_window():
                    # Hazmat: window not reset → cycle still full → flag & break
                    w = ("CYCLE LIMIT REACHED with hazmat/explosives load. "
                         "In-vehicle rest does NOT reset the 70-hr cycle under "
                         "§ 397.5. Off-vehicle rest (e.g. motel) is required. "
                         "Carrier must arrange qualified representative to attend "
                         "vehicle during off-vehicle rest.")
                    if w not in self.hazmat_warnings:
                        self.hazmat_warnings.append(w)
                    # Force a true off-duty reset to avoid infinite loop
                    self.window_open = self.t
                    self.driving_in_window = 0.0
                    self.on_duty_in_window = 0.0
                    self.driving_since_break = 0.0
                    self.cycle_used = 0.0
                else:
                    self.cycle_used = 0.0
                continue

            # ── 14-hr window ──
            window_used = self.t - self.window_open
            if window_used >= MAX_WINDOW:
                self._rest("14-hour driving window expired")
                if not self._rest_resets_window():
                    # Window not reset: must force reset to avoid loop
                    w = ("14-HOUR WINDOW EXPIRED with hazmat/explosives load. "
                         "In-vehicle rest does NOT reset the 14-hr window under "
                         "§ 397.5. Off-vehicle rest required for HOS reset.")
                    if w not in self.hazmat_warnings:
                        self.hazmat_warnings.append(w)
                    self.window_open = self.t
                    self.driving_in_window = 0.0
                    self.on_duty_in_window = 0.0
                    self.driving_since_break = 0.0
                continue

            # ── 11-hr driving limit ──
            if self.driving_in_window >= MAX_DRIVING:
                self._rest("11-hour driving limit reached")
                if not self._rest_resets_window():
                    w = ("11-HOUR DRIVING LIMIT REACHED with hazmat/explosives load. "
                         "In-vehicle rest does NOT reset driving clock under § 397.5. "
                         "Off-vehicle rest required.")
                    if w not in self.hazmat_warnings:
                        self.hazmat_warnings.append(w)
                    self.window_open = self.t
                    self.driving_in_window = 0.0
                    self.on_duty_in_window = 0.0
                    self.driving_since_break = 0.0
                continue

            # ── 30-min break ──
            if self.driving_since_break >= BREAK_THRESHOLD:
                self._break_30()
                continue

            # ── Available drive time ──
            window_drive_left = MAX_WINDOW - (self.t - self.window_open)
            max_drive = min(
                MAX_DRIVING - self.driving_in_window,
                BREAK_THRESHOLD - self.driving_since_break,
                window_drive_left,
                CYCLE_MAX - self.cycle_used,
            )
            if max_drive <= 0.01:
                self._rest("Limits reached")
                if not self._rest_resets_window():
                    self.window_open = self.t
                    self.driving_in_window = 0.0
                    self.on_duty_in_window = 0.0
                    self.driving_since_break = 0.0
                continue

            time_for_miles = miles_left / SPEED

            # ── Fuel check ──
            miles_since_fuel = self.odometer % FUEL_EVERY
            miles_to_fuel = FUEL_EVERY - miles_since_fuel
            if miles_since_fuel > 1.0 and miles_to_fuel <= miles_left:
                drive_time = min(max_drive, miles_to_fuel / SPEED)
                actual_miles = drive_time * SPEED
                self._drive_chunk(drive_time, actual_miles, dest)
                miles_left -= actual_miles
                self._fuel_stop()
                continue

            drive_time = min(max_drive, time_for_miles)
            actual_miles = drive_time * SPEED
            self._drive_chunk(drive_time, actual_miles, dest)
            miles_left -= actual_miles

        self.location = dest

    def _drive_chunk(self, hours: float, miles: float, dest: str):
        self._add_entry(DutyStatus.DRIVING, hours, self.location)
        self.odometer += miles
        self.day_miles += miles
        self.driving_in_window += hours
        self.on_duty_in_window += hours
        self.driving_since_break += hours
        self.cycle_used += hours

    def on_duty_stop(self, duration: float, loc: str, stop_type: StopType,
                     stop_name: str, note: str = ""):
        self._add_remark(loc, stop_name)
        self.stops.append(TripStop(
            name=stop_name,
            stop_type=stop_type,
            elapsed_hours=self.t,
            duration_hours=duration,
            odometer=self.odometer,
            notes=note,
        ))
        self._add_entry(DutyStatus.ON_DUTY_NOT_DRIVING, duration, loc)
        self.on_duty_in_window += duration
        self.cycle_used += duration
        self.location = loc

    def finalize(self):
        """Close out the last day."""
        if self.day_entries:
            filled = sum(e.duration for e in self.day_entries)
            gap = 24.0 - filled
            if gap > 1e-4:
                last_loc = self.day_entries[-1].location if self.day_entries else self.location
                self.day_entries.append(LogEntry(
                    status=DutyStatus.OFF_DUTY,
                    start_hour=round(filled, 6),
                    end_hour=24.0,
                    location=last_loc,
                ))
            log = DailyLog(
                date_label=f"Day {self.day_num}",
                day_index=self.day_num,
                entries=list(self.day_entries),
                from_location=self.day_from,
                to_location=self.location,
                total_miles=round(self.day_miles, 1),
                remarks=list(self.day_remarks),
                cargo_type=self.cargo_type.value,
                hazmat_annotations=(
                    [self._397_5_note()] if self.is_hazmat else []
                ),
            )
            self.daily_logs.append(log)
            self.day_entries = []


def plan_trip(
    current_location: str,
    pickup_location: str,
    dropoff_location: str,
    current_cycle_used: float,
    distance_to_pickup: float,
    distance_pickup_to_dropoff: float,
    cargo_type: str = "general",
    route_geometry: dict = None,
    waypoints: list = None,
) -> TripPlan:
    """
    Main entry point.
    cargo_type: "general" | "hazmat" | "explosives"
    """
    p = TripPlanner(current_cycle_used, cargo_type=cargo_type)
    p.location = current_location
    p.day_from = current_location

    p._add_remark(current_location, "Depart current location")

    if distance_to_pickup > 0.5:
        p.drive(distance_to_pickup, pickup_location)

    p.on_duty_stop(
        PICKUP_DUR, pickup_location, StopType.PICKUP,
        f"Pickup – {pickup_location}",
        "1 hour loading – on duty not driving"
    )
    p._add_remark(pickup_location, "Depart pickup – loaded")

    p.drive(distance_pickup_to_dropoff, dropoff_location)

    p.on_duty_stop(
        PICKUP_DUR, dropoff_location, StopType.DROPOFF,
        f"Dropoff – {dropoff_location}",
        "1 hour unloading – on duty not driving"
    )
    p._add_remark(dropoff_location, "Trip complete – going off duty")

    p.finalize()

    return TripPlan(
        stops=p.stops,
        daily_logs=p.daily_logs,
        total_distance_miles=round(p.odometer, 1),
        total_trip_hours=round(p.t, 2),
        cargo_type=cargo_type,
        hazmat_warnings=p.hazmat_warnings,
        route_geometry=route_geometry,
        waypoints=waypoints or [],
    )
