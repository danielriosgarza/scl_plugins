"""One glucose dose when the bloom's oxygen first piles up, and the end of the bloom at its second rise."""

from soft_control_loop.programs import skill


@skill
def oxygen_rise_dose(headspace_oxygen, memory, rise=4.461, dose=0.5361, rate=1.78, again=7.468, dip=0.6):
    """Return (ended, glucose_pump in mL/d) for the current step of the initial bloom.

    Call it at every step of the bloom once a daily sample has shown that the
    initial acetate is gone (acetate below about 3 mM), and stop calling it
    when the bloom is over. Keep the fresh gas lean (about 0.03 to 0.06 atm),
    the lamp full and the medium off, so that headspace oxygen shows the
    oxygen of the alga.

    When the oxygen first rises above rise, the alga lacks carbon dioxide; one
    dose of glucose (mL) is then given at rate (mL/d) until it is used. After
    the dose, a dip below dip * again followed by a rise above again tells
    that the ammonium is nearly gone: ended is then True and the caller ends
    the bloom.

    headspace_oxygen: the observable, kPa.
    memory: the program's memory dict; the state is kept under keys that
        start with oxygen_rise_dose_.
    """
    left = memory.get("oxygen_rise_dose_left")
    if left is None:
        if headspace_oxygen > rise:
            left = dose
            memory["oxygen_rise_dose_left"] = left
    elif left <= 0.0:
        if headspace_oxygen < dip * again:
            memory["oxygen_rise_dose_dip"] = True
        elif memory.get("oxygen_rise_dose_dip", False) and headspace_oxygen > again:
            return True, 0.0
    glucose = 0.0
    if left:
        glucose = min(rate, 6 * left)
        left = left - glucose / 6 if left - glucose / 6 > 1e-9 else 0.0
        memory["oxygen_rise_dose_left"] = left
    return False, glucose
