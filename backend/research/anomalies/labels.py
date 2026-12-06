"""Ground truth stays outside detector functions. Endpoints are inclusive day indices."""
EVENTS = {'normal': [], 'spike': [(90,90)], 'gradual': [(90,119)],
          'level_shift': [(90,119)], 'persistent_small': [(90,139)],
          'low_count': [(90,119)], 'weekday': [], 'volume_change': [],
          'missing_period': [(90,119)], 'partial_coverage': [(90,119)],
          'zero_variance': [(90,109)]}
