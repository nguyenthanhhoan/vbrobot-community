# sine-sweep

Worked example from the website guide (Develop → Test → Evaluate → Fix).

Sweeps every joint with a small phase-shifted sine velocity (0.2 per second,
below the smallest `max_velocity` of all seven profiles) and publishes a UI panel
with the tick and peak position. `keep_above_start` keeps joints whose minimum
is 0 (humanoid elbows and knees) from being driven below their start pose.

```bash
vbrobot-community validate plugins/sine-sweep
for p in industrial-6 linear-3 mobile quadruped humanoid humanoid-26 humanoid-42; do
  vbrobot-community run plugins/sine-sweep --trust-local --profile "$p" --ticks 200 --seed 42
done
```

Capabilities: `read_telemetry`, `plan_motion`, `ui_panel`. Simulation only.
