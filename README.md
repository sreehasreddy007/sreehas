# AI Assignment – Helicopter Relief Optimization

## Overview

This project applies Artificial Intelligence search algorithms to solve a problem regarding optimizing disaster relief operations using helicopters.

The objective is to maximize the value of relief supplies delivered to affected villages, given helicopter capacity, distance, and cost constraints.

The project is coded in Python 3, using standard libraries.

## Problem Description

The problem involves delivering three types of relief packets to villages:
- Dry food
- Wet food
- Other supplies

Each helicopter must begin and end each trip from its assigned base city.

The solution must consider:
- Helicopter weight capacity
- Maximum distance per trip
- Maximum total flying distance
- Village demand limits
- Fixed trip costs
- Distance-dependent fuel costs

The objective function is:

**Total Objective Value = Total Relief Value − Total Transportation Cost**

## Algorithms Implemented

### 1. Local Search

To find more deliveries to complete, the algorithm utilizes local search to choose various partial delivery plans, and extends them with other delivery actions.

Random choices are used to provide the search with alternatives, rather than following only one.

The best solution found during the search is saved.

### 2. Heuristic Search

The heuristic search uses a priority queue to explore promising states.

To evaluate potential value of remaining options in any state, an upper-bound estimate is calculated.

States that cannot improve the current best solution are pruned.

### 3. Branch and Bound

The branch-and-bound algorithm explores possible delivery plans using depth-first search.

The best solution found is saved and states with upper bound less than the value of the best solution found so far are pruned.

## Implementation Details

- Language: Python 3
- Search strategies: Local Search, Heuristic Search, Branch and Bound
- State representation: Delivery plan, village delivery counts, helicopter distance usage, and accumulated objective value
- Distance calculation: Euclidean distance
- Priority queue: Python `heapq`
- Randomized exploration: Python `random`
- Time management: Python `time`

During the search process, improved solutions are saved in the output file, to provide the user with at least one viable solution prior to the search being performed.

## Requirements

- Python 3
- Standard Python libraries only

No external packages are required.

## How to Run

### Default execution

```bash
python3 main.py input.txt output.txt
```

The default mode executes all three implemented strategies.

### Run Local Search

```bash
python3 main.py input.txt output.txt local
```

### Run Heuristic Search

```bash
python3 main.py input.txt output.txt heuristic
```

### Run Branch and Bound

```bash
python3 main.py input.txt output.txt bnb
```

### Run All Strategies

```bash
python3 main.py input.txt output.txt all
```

## Input Format

The input file contains:
- Processing time limit
- Maximum total helicopter distance
- Packet weights and values
- City coordinates
- Village coordinates and population
- Helicopter configuration and constraints

The input must follow the format specified in the assignment.

## Output Format

The output file contains a block for every helicopter.

Each block specifies:
- Helicopter ID
- Number of trips
- Packet quantities loaded for each trip
- Number of villages visited
- Village IDs and packet quantities delivered
- `-1` as the block terminator

## Conclusion

In this implementation we try various search strategies to find solution to this combinatorial optimization problem. We use randomized, heuristic, and upper-bound pruning search to try and find the most efficient solution for relief deliveries within the time limit.
