from config.settings import config


CLASS_RISK_WEIGHTS = config.RISK_WEIGHTS
TTC = config.TTC_THRESHOLDS
RISK = config.RISK_THRESHOLDS


class DecisionMaker:
    """
    Rule-based decision engine: CONTINUE / SLOW / AVOID / STOP.
    Generates human-readable explainability reasons for the SIH demo.
    """

    def decide(self, risk_data, ttc_data, selected_trajectory, tracks, environment):
        overall_risk = risk_data.get('overall_risk', 0.0)

        # Gather TTC info
        min_ttc = 30.0
        critical_obj = None
        for tid, info in ttc_data.items():
            if info['ttc'] < min_ttc:
                min_ttc = info['ttc']
                # Find corresponding track
                for t in tracks:
                    if t.id == tid:
                        critical_obj = t
                        break

        no_safe_path = selected_trajectory is None

        # ── STOP ──────────────────────────────────────────────────────
        if no_safe_path:
            reason = (
                f"No collision-free trajectory available. "
                f"All {len(tracks)} object corridors are blocked. "
                f"Emergency stop initiated."
            )
            return 'STOP', reason, '#FF0000'

        if min_ttc <= TTC['critical'] and critical_obj is not None:
            reason = (
                f"CRITICAL: {critical_obj.obj_class.capitalize()} #{critical_obj.id} "
                f"on collision course. TTC={min_ttc:.1f}s. "
                f"Risk={overall_risk:.2f}. Emergency stop."
            )
            return 'STOP', reason, '#FF0000'

        # ── AVOID ─────────────────────────────────────────────────────
        if overall_risk > RISK['critical'] or min_ttc < TTC['warning']:
            if critical_obj:
                unc = round(1.0 - critical_obj.tracking_confidence, 2)
                reason = (
                    f"{critical_obj.obj_class.capitalize()} #{critical_obj.id} predicted to intersect "
                    f"ego trajectory. TTC={min_ttc:.1f}s. "
                    f"Prediction uncertainty={unc:.2f}. "
                    f"Overall risk={overall_risk:.2f}. "
                    f"Alternative safe trajectory selected — steering away."
                )
            else:
                reason = (
                    f"High risk corridor detected. Overall risk={overall_risk:.2f}. "
                    f"TTC={min_ttc:.1f}s. Replanning to safer trajectory."
                )
            return 'AVOID', reason, '#FF8C00'

        # ── SLOW ──────────────────────────────────────────────────────
        if overall_risk > RISK['warning'] or min_ttc < TTC['caution']:
            if critical_obj:
                reason = (
                    f"{critical_obj.obj_class.capitalize()} #{critical_obj.id} nearby. "
                    f"TTC={min_ttc:.1f}s — CAUTION. "
                    f"Risk={overall_risk:.2f}. Reducing speed for safety margin."
                )
            else:
                reason = (
                    f"Elevated risk={overall_risk:.2f}. "
                    f"TTC={min_ttc:.1f}s. Slowing to maintain safe gap."
                )
            return 'SLOW', reason, '#FFD700'

        # ── CAUTION (another SLOW) ─────────────────────────────────────
        if overall_risk > RISK['caution']:
            reason = (
                f"Objects in vicinity. Risk={overall_risk:.2f}. "
                f"Proceeding cautiously at reduced speed."
            )
            return 'SLOW', reason, '#FFD700'

        # ── CONTINUE ──────────────────────────────────────────────────
        if tracks:
            reason = (
                f"Path clear. {len(tracks)} object(s) tracked — all at safe distances. "
                f"TTC={min_ttc:.1f}s. Risk={overall_risk:.2f}. Proceeding normally."
            )
        else:
            reason = "No obstacles detected. Road ahead clear. Proceeding at target speed."

        return 'CONTINUE', reason, '#00FF88'
