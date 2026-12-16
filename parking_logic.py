import heapq
import math
from collections import deque
from random import Random


# ==================================================
# هذا الجزء تبع خوارزمية: Grid Environment & State Representation (Week 2)
# 1. Simulated City Map
# ==================================================

# R = Road
# E = Entry
# P = Parking (5 spots: 3 ground, 2 upper)
# D = Destination
# # = Wall

CITY = [
    'ERRPRR#',
    'R#RPRRR',
    'PRRRRPR',
    'R#RR#RR',
    'RRPRRRD',
]

START = (0, 0)
DESTINATION = (4, 6)

SPOTS = [
    (r, c)
    for r, row in enumerate(CITY)
    for c, cell in enumerate(row)
    if cell == 'P'
]

# True = Occupied, False = Free (5 parking spots)
OCCUPIED = dict(zip(SPOTS, [False, True, False, False, False]))

BLOCK_METERS = 50
DRIVING_METERS_PER_MINUTE = 250
WALKING_METERS_PER_MINUTE = 80


# ==================================================
# هذا الجزء تبع خوارزمية: Manhattan Distance Heuristic (Week 5)
# 2. Manhattan Distance
# ==================================================

def manhattan_distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ==================================================
# هذا الجزء تبع خوارزمية: Valid Neighbor / Action Expansion (Week 2 & Week 4)
# 3. Available Directions
# ==================================================

def neighbors(grid, cell, goal, walking=False):

    r, c = cell

    allowed = {'R', 'E', 'D'} if walking else {'R', 'E'}

    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:

        nr, nc = r + dr, c + dc

        if 0 <= nr < len(grid) and 0 <= nc < len(grid[nr]):

            tile = grid[nr][nc]

            if tile in allowed or (
                (nr, nc) == goal and tile == 'P'
            ):
                yield nr, nc


# ==================================================
# هذا الجزء تبع خوارزمية: Breadth-First Search - BFS (Week 4)
# 4. Breadth-First Search (BFS)
# ==================================================

def bfs_shortest_path(grid, start, goal, walking=False):

    queue = deque([(start, [start])])
    visited = {start}

    while queue:

        current, path = queue.popleft()

        if current == goal:
            return path

        for nxt in neighbors(grid, current, goal, walking):

            if nxt not in visited:

                visited.add(nxt)
                queue.append((nxt, path + [nxt]))

    return None


# ==================================================
# هذا الجزء تبع خوارزمية: A* Search Algorithm - f(n) = g(n) + h(n) (Week 5)
# 5. A* Search
# ==================================================

def astar_path(grid, start, goal):

    queue = [
        (manhattan_distance(start, goal), 0, start, [start])
    ]

    best = {start: 0}

    while queue:

        _, g, current, path = heapq.heappop(queue)

        if g != best[current]:
            continue

        if current == goal:
            return path, g

        for nxt in neighbors(grid, current, goal):

            new_g = g + 1

            if new_g < best.get(nxt, math.inf):

                best[nxt] = new_g

                h = manhattan_distance(nxt, goal)

                f = new_g + h

                heapq.heappush(
                    queue,
                    (f, new_g, nxt, path + [nxt])
                )

    return None, math.inf


# ==================================================
# هذا الجزء تبع خوارزمية: Historical Data Generation for Probabilistic Model (Week 9)
# 6. Historical Occupancy Data
# ==================================================

def generate_history(spots, days=60):

    rng = Random(42)
    history = []

    for _ in range(days):

        for hour in range(24):

            for i, spot in enumerate(spots):

                busy = 8 <= hour <= 17

                probability = (
                    0.25 if busy else 0.75
                ) + 0.10 * i

                free = rng.random() < min(probability, 0.95)

                history.append((spot, hour, free))

    return history


# ==================================================
# هذا الجزء تبع خوارزمية: Probabilistic Reasoning & Laplace Smoothing (Week 9)
# 7. Learning - Parking Availability Prediction
# ==================================================

class AvailabilityModel:

    def fit(self, history):

        self.counts = {}

        for spot, hour, free in history:

            count = self.counts.setdefault(
                (spot, hour), [0, 0]
            )

            count[0] += int(free)
            count[1] += 1

        return self

    def predict(self, spot, hour):

        free, total = self.counts.get(
            (spot, hour), (0, 0)
        )

        # Laplace Smoothing
        return (free + 1) / (total + 2)


# ==================================================
# هذا الجزء تبع خوارزمية: Cost-Based Optimization & Decision Making (Week 5 & Week 9)
# 8. Optimization - Best Parking Recommendation
# ==================================================

def recommend(
    grid,
    start,
    destination,
    spots,
    occupied,
    model,
    hour
):

    results = []

    for spot in spots:

        # Skip occupied parking spots
        if occupied[spot]:
            continue

        # Calculate shortest driving path using A*
        driving_path, steps = astar_path(
            grid, start, spot
        )

        # Calculate shortest walking path using BFS
        walking_path = bfs_shortest_path(
            grid, spot, destination, walking=True
        )

        # Skip unreachable parking spots
        if driving_path is None or walking_path is None:
            continue

        # Calculate driving distance
        driving = steps * BLOCK_METERS

        # Calculate walking distance
        walking = (len(walking_path) - 1) * BLOCK_METERS

        # Calculate estimated arrival hour
        arrival_hour = int(
            (
                hour
                + driving / DRIVING_METERS_PER_MINUTE / 60
            ) % 24
        )

        # Predict parking availability
        probability = model.predict(spot, arrival_hour)

        # Calculate estimated waiting time
        waiting = (1 - probability) * 10

        # Convert distances into time
        driving_time = driving / DRIVING_METERS_PER_MINUTE

        walking_time = walking / WALKING_METERS_PER_MINUTE

        # Cost Function
        cost = driving_time + walking_time + waiting

        results.append({
            'spot': spot,
            'driving': driving,
            'walking': walking,
            'probability': probability,
            'waiting': waiting,
            'cost': cost,
            'driving_path': driving_path,
            'walking_path': walking_path
        })

    # Sort parking spots by minimum total cost
    return sorted(results, key=lambda x: x['cost'])


# ==================================================
# هذا الجزء تبع خوارزمية: Main Execution & Evaluation Pipeline
# 9. Main Program
# ==================================================

def main():

    hour = 10

    # Generate historical data and train the model
    history = generate_history(SPOTS)

    model = AvailabilityModel().fit(history)

    print("=" * 50)
    print("SMART PARKING ASSISTANT")
    print("=" * 50)

    # Display city map
    print("\nCity Map:")
    print("F = Free, O = Occupied")
    print("E = Entry, D = Destination")
    print("R = Road, # = Wall\n")

    for r, row in enumerate(CITY):

        print(
            ' '.join(
                (
                    'O' if OCCUPIED[(r, c)] else 'F'
                ) if cell == 'P' else cell
                for c, cell in enumerate(row)
            )
        )

    # Display predicted parking availability
    print(f"\nAvailability Predictions at {hour:02}:00")
    print("-" * 50)

    for spot in SPOTS:

        probability = model.predict(spot, hour)

        status = "Occupied" if OCCUPIED[spot] else "Free"

        print(
            f"Parking {spot}: "
            f"{probability:.1%} | Status: {status}"
        )

    # Find the best parking recommendation
    results = recommend(
        CITY,
        START,
        DESTINATION,
        SPOTS,
        OCCUPIED,
        model,
        hour
    )

    # Display all available parking options
    print("\nAvailable Parking Options:")
    print("-" * 50)

    for item in results:

        print(f"\nParking Spot: {item['spot']}")

        print(
            f"Driving Distance: {item['driving']} m"
        )

        print(
            f"Walking Distance: {item['walking']} m"
        )

        print(
            f"Availability: {item['probability']:.1%}"
        )

        print(
            f"Expected Waiting Time: "
            f"{item['waiting']:.2f} min"
        )

        print(
            f"Total Cost: {item['cost']:.2f} min"
        )

    # Handle the case where no parking is available
    if not results:

        print("\nNo reachable free parking spot.")

        return

    # Select the parking spot with the lowest cost
    best = results[0]

    print("\n" + "=" * 50)
    print("BEST PARKING RECOMMENDATION")
    print("=" * 50)

    print(f"Recommended Parking: {best['spot']}")

    print(
        f"Predicted Availability: {best['probability']:.1%}"
    )

    print(
        f"Driving Distance: {best['driving']} m"
    )

    print(
        f"Walking Distance: {best['walking']} m"
    )

    print(
        f"Expected Waiting Time: {best['waiting']:.2f} min"
    )

    print(
        f"Minimum Total Cost: {best['cost']:.2f} min"
    )

    # Display shortest routes
    print("\nA* Driving Route:")
    print(best['driving_path'])

    print("\nBFS Driving Route:")
    print(
        bfs_shortest_path(
            CITY, START, best['spot']
        )
    )

    print("\nBFS Walking Route:")
    print(best['walking_path'])


# ==================================================
# Run Program
# ==================================================
