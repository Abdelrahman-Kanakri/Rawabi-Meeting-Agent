### The commands you’ll use day to day

| Command | What it does | Data kept? |
|---|---|---|
| `docker compose stop` | Stops the container | Yes |
| `docker compose start` | Starts it again | Yes |
| `docker compose down` | Removes the container | Yes, the volume stays |
| `docker compose down -v` | Removes the container and the volume | No — this deletes all the data |