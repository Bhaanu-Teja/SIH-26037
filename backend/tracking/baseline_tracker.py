import numpy as np
from scipy.optimize import linear_sum_assignment
from dataclasses import dataclass
from typing import List, Tuple
from tracking.base import Tracker

@dataclass
class TrackedObject:
    id: int
    obj_class: str
    x: float; y: float; vx: float; vy: float
    heading: float; speed: float
    confidence: float; tracking_confidence: float; distance: float
    age: int; miss_count: int; hit_count: int
    kf_state: np.ndarray; kf_cov: np.ndarray
    history: List[Tuple[float,float]]

class BaselineTracker(Tracker):
    def __init__(self):
        self.reset()
        
    def reset(self):
        self.tracks = []
        self.next_id = 1
        
    def update(self, detections):
        if not detections:
            for t in self.tracks: t.miss_count += 1
            self.tracks = [t for t in self.tracks if t.miss_count < 5]
            return self.tracks
            
        if not self.tracks:
            for d in detections: self._create_track(d)
            return self.tracks
            
        cost_matrix = np.zeros((len(self.tracks), len(detections)))
        for i, t in enumerate(self.tracks):
            for j, d in enumerate(detections):
                cost_matrix[i, j] = ((t.x - d['x'])**2 + (t.y - d['y'])**2)**0.5
                
        row_ind, col_ind = linear_sum_assignment(cost_matrix)
        
        matched_tracks = set()
        matched_dets = set()
        
        for r, c in zip(row_ind, col_ind):
            if cost_matrix[r, c] < 50.0:
                self._update_track(self.tracks[r], detections[c])
                matched_tracks.add(r)
                matched_dets.add(c)
                
        for i, t in enumerate(self.tracks):
            if i not in matched_tracks:
                t.miss_count += 1
                
        for j, d in enumerate(detections):
            if j not in matched_dets:
                self._create_track(d)
                
        self.tracks = [t for t in self.tracks if t.miss_count < 5]
        return self.tracks
        
    def _create_track(self, d):
        t = TrackedObject(
            id=d.get('obj_id', self.next_id), obj_class=d['class'],
            x=d['x'], y=d['y'], vx=d['vx'], vy=d['vy'],
            heading=d['heading'], speed=(d['vx']**2 + d['vy']**2)**0.5,
            confidence=d['confidence'], tracking_confidence=0.5, distance=d['distance'],
            age=1, miss_count=0, hit_count=1,
            kf_state=np.array([d['x'], d['y'], d['vx'], d['vy']]),
            kf_cov=np.eye(4), history=[(d['x'], d['y'])]
        )
        self.tracks.append(t)
        self.next_id += 1
        
    def _update_track(self, t, d):
        t.x = d['x']; t.y = d['y']
        t.vx = d['vx']; t.vy = d['vy']
        t.hit_count += 1
        t.miss_count = 0
        t.tracking_confidence = min(d['confidence'], t.hit_count / (t.hit_count + t.miss_count))
        t.history.append((t.x, t.y))
        if len(t.history) > 10: t.history.pop(0)
