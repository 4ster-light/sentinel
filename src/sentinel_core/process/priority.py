"""CPU and I/O scheduling priority"""

import psutil


def _apply_process_priority(
	pid: int,
	nice: int | None,
	ionice_ioclass: str | None,
	ionice_value: int | None,
) -> list[str]:
	warnings: list[str] = []
	proc = psutil.Process(pid)
	if nice is not None:
		try:
			proc.nice(nice)
		except (psutil.Error, PermissionError, OSError, AttributeError) as e:
			warnings.append(f"Could not set CPU priority (nice={nice}): {e}. Using default CPU priority.")

	if ionice_ioclass is None:
		return warnings

	resolved_value: int | None = None
	if ionice_ioclass == "idle":
		pass
	elif ionice_ioclass == "best_effort":
		resolved_value = ionice_value if ionice_value is not None else 4
		if not 0 <= resolved_value <= 7:
			raise ValueError("ionice best-effort priority must be between 0 and 7")
	elif ionice_ioclass == "realtime":
		resolved_value = ionice_value if ionice_value is not None else 0
		if not 0 <= resolved_value <= 7:
			raise ValueError("ionice realtime priority must be between 0 and 7")
	else:
		raise ValueError(f"unknown ionice class: {ionice_ioclass}")

	if not hasattr(psutil, "IOPRIO_CLASS_IDLE"):
		warnings.append("I/O scheduling class (ionice) is not available on this platform; ionice was skipped.")
		return warnings

	ionice_fn = getattr(proc, "ionice", None)
	if ionice_fn is None:
		warnings.append("I/O scheduling class (ionice) is not available on this platform; ionice was skipped.")
		return warnings

	try:
		if ionice_ioclass == "idle":
			ionice_fn(psutil.IOPRIO_CLASS_IDLE)
		elif ionice_ioclass == "best_effort":
			ionice_fn(psutil.IOPRIO_CLASS_BE, resolved_value)
		else:
			ionice_fn(psutil.IOPRIO_CLASS_RT, resolved_value)
	except (psutil.Error, PermissionError, OSError, ValueError) as e:
		warnings.append(f"Could not apply ionice ({ionice_ioclass}): {e}. Using default I/O scheduling.")

	return warnings
