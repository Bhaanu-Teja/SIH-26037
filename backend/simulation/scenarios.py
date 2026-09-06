from dataclasses import dataclass, field
from typing import List, Dict

@dataclass
class ScenarioConfig:
    name: str
    display_name: str
    description: str
    initial_objects: List[Dict]
    event_triggers: List[Dict]
    ego_speed: float
    duration: float

SCENARIOS = {
    'normal_traffic': ScenarioConfig(
        name='normal_traffic',
        display_name='Normal Unstructured Traffic',
        description='Typical Indian road with mixed traffic — vehicles, motorcycles, and pedestrians moving without lane discipline.',
        initial_objects=[
            {'class': 'vehicle',     'x': 390.0, 'y': 450.0, 'vx':  2.0, 'vy': -4.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'vehicle',     'x': 480.0, 'y': 380.0, 'vx': -1.5, 'vy': -5.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'motorcycle',  'x': 330.0, 'y': 520.0, 'vx':  1.0, 'vy': -7.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'motorcycle',  'x': 500.0, 'y': 600.0, 'vx': -2.0, 'vy': -6.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'pedestrian',  'x': 130.0, 'y': 550.0, 'vx':  0.3, 'vy': -0.5, 'heading': 1.2,  'behavior': 'walking'},
            {'class': 'pedestrian',  'x': 650.0, 'y': 480.0, 'vx': -0.4, 'vy': -0.3, 'heading': 1.9,  'behavior': 'walking'},
        ],
        event_triggers=[],
        ego_speed=10.0, duration=60.0
    ),

    'pedestrian_crossing': ScenarioConfig(
        name='pedestrian_crossing',
        display_name='Sudden Pedestrian Crossing',
        description='Pedestrians dart across the road unexpectedly, forcing the ego vehicle to detect, predict, and avoid.',
        initial_objects=[
            {'class': 'vehicle',    'x': 430.0, 'y': 420.0, 'vx':  0.0, 'vy': -4.5, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'motorcycle', 'x': 360.0, 'y': 550.0, 'vx':  0.0, 'vy': -6.0, 'heading': 1.57, 'behavior': 'driving'},
        ],
        event_triggers=[
            {'time': 3.0, 'action': 'spawn', 'obj_class': 'pedestrian',
             'x': 115.0, 'y': 590.0, 'vx': 5.5, 'vy': -0.2, 'heading': 0.0, 'behavior': 'darting'},
            {'time': 5.0, 'action': 'spawn', 'obj_class': 'pedestrian',
             'x': 690.0, 'y': 480.0, 'vx': -5.0, 'vy': 0.1, 'heading': 3.14, 'behavior': 'darting'},
        ],
        ego_speed=10.0, duration=60.0
    ),

    'cattle_road': ScenarioConfig(
        name='cattle_road',
        display_name='Cattle Entering Road',
        description='Cattle wander onto the road from the left shoulder — unpredictable, slow-moving, high safety margin.',
        initial_objects=[
            {'class': 'cattle', 'x': 160.0, 'y': 400.0, 'vx': 1.5, 'vy':  0.3, 'heading': 0.2, 'behavior': 'wandering'},
            {'class': 'cattle', 'x': 125.0, 'y': 460.0, 'vx': 2.0, 'vy': -0.5, 'heading': 0.3, 'behavior': 'wandering'},
            {'class': 'cattle', 'x': 190.0, 'y': 510.0, 'vx': 1.0, 'vy':  0.8, 'heading': 0.1, 'behavior': 'wandering'},
            {'class': 'vehicle', 'x': 480.0, 'y': 350.0, 'vx': 0.0, 'vy': -3.0, 'heading': 1.57, 'behavior': 'driving'},
        ],
        event_triggers=[
            {'time': 4.0, 'action': 'spawn', 'obj_class': 'cattle',
             'x': 105.0, 'y': 550.0, 'vx': 3.0, 'vy': 0.0, 'heading': 0.0, 'behavior': 'wandering'},
        ],
        ego_speed=8.0, duration=60.0
    ),

    'vehicle_merging': ScenarioConfig(
        name='vehicle_merging',
        display_name='Vehicle Suddenly Merging',
        description='A vehicle on the right shoulder aggressively merges into the ego vehicle path without warning.',
        initial_objects=[
            {'class': 'vehicle',    'x': 620.0, 'y': 480.0, 'vx': -2.5, 'vy': -5.0, 'heading': 1.9, 'behavior': 'merging'},
            {'class': 'motorcycle', 'x': 350.0, 'y': 420.0, 'vx':  1.0, 'vy': -7.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'vehicle',    'x': 460.0, 'y': 350.0, 'vx':  0.0, 'vy': -4.0, 'heading': 1.57, 'behavior': 'driving'},
        ],
        event_triggers=[
            {'time': 2.5, 'action': 'spawn', 'obj_class': 'vehicle',
             'x': 660.0, 'y': 640.0, 'vx': -3.5, 'vy': -5.5, 'heading': 2.1, 'behavior': 'merging'},
        ],
        ego_speed=12.0, duration=60.0
    ),

    'sudden_obstacle': ScenarioConfig(
        name='sudden_obstacle',
        display_name='Unexpected Obstacle in Path',
        description='A stationary obstacle (fallen debris/broken vehicle) appears directly in the ego path.',
        initial_objects=[
            {'class': 'obstacle',   'x': 405.0, 'y': 370.0, 'vx': 0.0, 'vy': 0.0, 'heading': 0.0, 'behavior': 'stationary'},
            {'class': 'vehicle',    'x': 320.0, 'y': 500.0, 'vx': 1.0, 'vy': -3.5, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'motorcycle', 'x': 500.0, 'y': 550.0, 'vx': -1.0, 'vy': -6.0, 'heading': 1.57, 'behavior': 'driving'},
        ],
        event_triggers=[
            {'time': 5.0, 'action': 'spawn', 'obj_class': 'obstacle',
             'x': 395.0, 'y': 250.0, 'vx': 0.0, 'vy': 0.0, 'heading': 0.0, 'behavior': 'stationary'},
        ],
        ego_speed=10.0, duration=60.0
    ),

    'dense_traffic': ScenarioConfig(
        name='dense_traffic',
        display_name='Dense Mixed Traffic',
        description='Heavy unstructured traffic — multiple vehicles, motorcycles, and pedestrians in chaotic mix.',
        initial_objects=[
            {'class': 'vehicle',    'x': 380.0, 'y': 430.0, 'vx':  1.5, 'vy': -3.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'vehicle',    'x': 450.0, 'y': 370.0, 'vx': -1.0, 'vy': -4.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'vehicle',    'x': 310.0, 'y': 500.0, 'vx':  2.0, 'vy': -3.5, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'vehicle',    'x': 530.0, 'y': 460.0, 'vx': -2.5, 'vy': -3.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'motorcycle', 'x': 350.0, 'y': 560.0, 'vx':  1.0, 'vy': -7.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'motorcycle', 'x': 470.0, 'y': 540.0, 'vx': -1.5, 'vy': -6.5, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'motorcycle', 'x': 420.0, 'y': 620.0, 'vx':  0.5, 'vy': -8.0, 'heading': 1.57, 'behavior': 'driving'},
            {'class': 'pedestrian', 'x': 140.0, 'y': 480.0, 'vx':  0.8, 'vy': -0.3, 'heading': 0.3, 'behavior': 'walking'},
            {'class': 'pedestrian', 'x': 660.0, 'y': 510.0, 'vx': -0.6, 'vy': -0.2, 'heading': 2.9, 'behavior': 'walking'},
            {'class': 'pedestrian', 'x': 200.0, 'y': 400.0, 'vx':  1.2, 'vy':  0.1, 'heading': 0.1, 'behavior': 'walking'},
        ],
        event_triggers=[],
        ego_speed=5.0, duration=60.0
    ),

    'multiple_hazards': ScenarioConfig(
        name='multiple_hazards',
        display_name='Multiple Simultaneous Hazards',
        description='Worst case: cattle on road + pedestrian darting + vehicle merging simultaneously.',
        initial_objects=[
            {'class': 'cattle',     'x': 320.0, 'y': 380.0, 'vx': 1.8, 'vy': -0.5, 'heading': 0.3, 'behavior': 'wandering'},
            {'class': 'vehicle',    'x': 580.0, 'y': 420.0, 'vx': -2.0, 'vy': -4.5, 'heading': 2.0, 'behavior': 'merging'},
        ],
        event_triggers=[
            {'time': 2.5, 'action': 'spawn', 'obj_class': 'pedestrian',
             'x': 680.0, 'y': 550.0, 'vx': -5.5, 'vy': -0.3, 'heading': 3.14, 'behavior': 'darting'},
            {'time': 4.0, 'action': 'spawn', 'obj_class': 'cattle',
             'x': 120.0, 'y': 480.0, 'vx': 3.0, 'vy':  0.5, 'heading': 0.2, 'behavior': 'wandering'},
        ],
        ego_speed=8.0, duration=60.0
    ),

    'changing_conditions': ScenarioConfig(
        name='changing_conditions',
        display_name='Changing Traffic Conditions',
        description='Starts clear, then progressively adds vehicles, then an obstacle blocks the path.',
        initial_objects=[
            {'class': 'vehicle', 'x': 430.0, 'y': 400.0, 'vx': 0.0, 'vy': -4.0, 'heading': 1.57, 'behavior': 'driving'},
        ],
        event_triggers=[
            {'time': 4.0, 'action': 'spawn', 'obj_class': 'motorcycle',
             'x': 360.0, 'y': 650.0, 'vx': 0.5, 'vy': -7.0, 'heading': 1.57, 'behavior': 'driving'},
            {'time': 6.0, 'action': 'spawn', 'obj_class': 'vehicle',
             'x': 500.0, 'y': 700.0, 'vx': -1.0, 'vy': -5.0, 'heading': 1.57, 'behavior': 'driving'},
            {'time': 8.0, 'action': 'spawn', 'obj_class': 'pedestrian',
             'x': 120.0, 'y': 500.0, 'vx': 5.0, 'vy': -0.1, 'heading': 0.0, 'behavior': 'darting'},
            {'time': 11.0, 'action': 'spawn', 'obj_class': 'obstacle',
             'x': 410.0, 'y': 320.0, 'vx': 0.0, 'vy': 0.0, 'heading': 0.0, 'behavior': 'stationary'},
        ],
        ego_speed=10.0, duration=90.0
    ),

    'random': ScenarioConfig(
        name='random',
        display_name='🎲 Random Scenario',
        description='Randomised mix of hazards — different every time.',
        initial_objects=[],
        event_triggers=[],
        ego_speed=10.0, duration=60.0
    ),
}
