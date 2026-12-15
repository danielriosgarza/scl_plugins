"""pH setpoint and acid-guard room that follow the acetate pool."""

from soft_control_loop.programs import skill


@skill
def acetate_led_setpoint(acetate, ph_set=6.715, acetate_full=6.0, drop=0.2, guard_room=0.25):
    """Return (setpoint, room) for the glucose loop and its acid guard.

    setpoint: pH that the glucose loop should aim at now.
    room: extra distance below the setpoint at which the acid guard may begin
        to cut the feed. With acid_taper, pass
        ph_guard = max(6.2, setpoint - 0.08 - room).

    Call it at every step; it keeps no state. Pause the integral of the pH
    loop while the setpoint is well below ph_set.

    acetate: latest sample, mM; None before the first sample, which gives the
        usual setpoint and no extra room.
    ph_set: pH to hold once the acetate pool is full.
    acetate_full: acetate of a full pool, mM. Both outputs are back at their
        usual values above 0.92 of it, and at their lowest below 0.45 of it.
    drop: largest fall of the setpoint.
    guard_room: largest extra room for the guard.
    """
    if acetate is None:
        return ph_set, 0.0
    shortage = min(1.0, max(0.0, 1.0 - acetate / acetate_full))
    recovery = min(1.0, max(0.0, (shortage - 0.08) / 0.47)) ** 0.75
    return ph_set - drop * recovery, guard_room * recovery
