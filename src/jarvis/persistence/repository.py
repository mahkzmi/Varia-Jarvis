from __future__ import annotations

import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from .database import Database
from ..agent.validation import ProfileValidationError, validate_profile_payload

class StorageNotFoundError(LookupError):
    pass

class StorageValidationError(ValueError):
    pass

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')

def _id() -> str:
    return str(uuid.uuid4())

def _json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    except (TypeError, ValueError) as exc:
        raise StorageValidationError(f'Value is not valid JSON data: {exc}') from exc

def _required_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise StorageValidationError(f'{field} is required')
    return value.strip()

def _optional_number(value: Optional[float], field: str, minimum: Optional[float] = None, maximum: Optional[float] = None):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise StorageValidationError(f'{field} must be a finite number')
    if minimum is not None and value < minimum:
        raise StorageValidationError(f'{field} must be >= {minimum}')
    if maximum is not None and value > maximum:
        raise StorageValidationError(f'{field} must be <= {maximum}')
    return float(value)

class FarmRepository:
    """All reads/writes require owner_id; never expose cross-owner lookup methods."""
    def __init__(self, database: Database):
        self.db = database

    def create_farm(self, owner_id: str, name: str, *, location_name=None, latitude=None, longitude=None, crop=None, cultivar=None, profile=None) -> dict:
        owner_id = _required_text(owner_id, 'owner_id')
        name = _required_text(name, 'name')
        lat = _optional_number(latitude, 'latitude', -90, 90)
        lon = _optional_number(longitude, 'longitude', -180, 180)
        profile = {} if profile is None else profile
        try:
            profile = validate_profile_payload(profile)
        except ProfileValidationError as exc:
            raise StorageValidationError(str(exc)) from exc
        farm_id, now = _id(), _now()
        with self.db.connect() as conn:
            conn.execute('INSERT INTO farms(id,owner_id,name,location_name,latitude,longitude,crop,cultivar,profile_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?, ?,?::jsonb,?,?)',
                         (farm_id, owner_id, name, location_name, lat, lon, crop, cultivar, _json(profile), now, now))
            self._audit(conn, owner_id, farm_id, 'farm.created', farm_id, {'name': name})
        return self.get_farm(owner_id, farm_id)

    def get_farm(self, owner_id: str, farm_id: str) -> dict:
        with self.db.connect() as conn:
            row = conn.execute('SELECT * FROM farms WHERE owner_id=? AND id=? AND archived_at IS NULL', (owner_id, farm_id)).fetchone()
        if row is None:
            raise StorageNotFoundError('Farm not found')
        return self._farm_dict(row)

    def list_farms(self, owner_id: str, *, include_archived=False) -> list[dict]:
        sql = 'SELECT * FROM farms WHERE owner_id=?'
        if not include_archived:
            sql += ' AND archived_at IS NULL'
        sql += ' ORDER BY updated_at DESC'
        with self.db.connect() as conn:
            rows = conn.execute(sql, (owner_id,)).fetchall()
        return [self._farm_dict(r) for r in rows]

    def update_farm_profile(self, owner_id: str, farm_id: str, profile: dict | None = None, **fields) -> dict:
        if profile is not None and not isinstance(profile, dict):
            raise StorageValidationError('profile must be an object')
        allowed = {'name','location_name','latitude','longitude','crop','cultivar'}
        unknown = set(fields) - allowed
        if unknown:
            raise StorageValidationError(f'Unsupported farm fields: {sorted(unknown)}')
        if 'name' in fields:
            fields['name'] = _required_text(fields['name'], 'name')
        if 'latitude' in fields:
            fields['latitude'] = _optional_number(fields['latitude'], 'latitude', -90, 90)
        if 'longitude' in fields:
            fields['longitude'] = _optional_number(fields['longitude'], 'longitude', -180, 180)
        with self.db.connect() as conn:
            row = conn.execute(
                'SELECT profile_json FROM farms WHERE owner_id=? AND id=? AND archived_at IS NULL',
                (owner_id, farm_id),
            ).fetchone()
            if row is None:
                raise StorageNotFoundError('Farm not found')
            merged_profile = json.loads(row['profile_json'])
            if profile is not None:
                try:
                    merged_profile = validate_profile_payload(profile, base=merged_profile)
                except ProfileValidationError as exc:
                    raise StorageValidationError(str(exc)) from exc
            assignments = ['profile_json=?::jsonb', 'updated_at=?'] + [f'{key}=?' for key in fields]
            values = [_json(merged_profile), _now(), *fields.values(), owner_id, farm_id]
            cur = conn.execute(
                f"UPDATE farms SET {','.join(assignments)} WHERE owner_id=? AND id=? AND archived_at IS NULL",
                values,
            )
            if cur.rowcount != 1:
                raise StorageNotFoundError('Farm not found')
            self._audit(conn, owner_id, farm_id, 'farm.profile_updated', farm_id, {'fields': sorted(fields)})
        return self.get_farm(owner_id, farm_id)

    def archive_farm(self, owner_id: str, farm_id: str) -> None:
        with self.db.connect() as conn:
            cur = conn.execute('UPDATE farms SET archived_at=?,updated_at=? WHERE owner_id=? AND id=? AND archived_at IS NULL', (_now(), _now(), owner_id, farm_id))
            if cur.rowcount != 1:
                raise StorageNotFoundError('Farm not found')
            self._audit(conn, owner_id, farm_id, 'farm.archived', farm_id, {})

    def add_irrigation_event(self, owner_id: str, farm_id: str, occurred_at: str, *, net_depth_mm=None, gross_depth_mm=None, volume_liters=None, duration_minutes=None, method=None, notes=None, source='user') -> dict:
        self._ensure_farm(owner_id, farm_id)
        vals = [_optional_number(net_depth_mm,'net_depth_mm',0), _optional_number(gross_depth_mm,'gross_depth_mm',0), _optional_number(volume_liters,'volume_liters',0), _optional_number(duration_minutes,'duration_minutes',0)]
        event_id, now = _id(), _now()
        with self.db.connect() as conn:
            conn.execute('INSERT INTO irrigation_events(id,owner_id,farm_id,occurred_at,net_depth_mm,gross_depth_mm,volume_liters,duration_minutes,method,notes,source,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                         (event_id,owner_id,farm_id,_required_text(occurred_at,'occurred_at'),*vals,method,notes,_required_text(source,'source'),now))
            self._audit(conn,owner_id,farm_id,'irrigation.recorded',event_id,{'source':source})
        return self.get_irrigation_event(owner_id, event_id)

    def get_irrigation_event(self, owner_id: str, event_id: str) -> dict:
        return self._get_child(owner_id, event_id, 'irrigation_events', 'Irrigation event not found')

    def list_irrigation_events(self, owner_id: str, farm_id: str, *, limit=100) -> list[dict]:
        self._ensure_farm(owner_id,farm_id)
        limit = self._limit(limit)
        with self.db.connect() as conn:
            rows = conn.execute('SELECT * FROM irrigation_events WHERE owner_id=? AND farm_id=? ORDER BY occurred_at DESC LIMIT ?', (owner_id,farm_id,limit)).fetchall()
        return [dict(r) for r in rows]

    def add_soil_observation(self, owner_id: str, farm_id: str, observed_at: str, *, theta_vwc=None, depletion_mm=None, ec_ds_m=None, ec_basis=None, measurement_depth_cm=None, sensor_or_method=None, notes=None) -> dict:
        self._ensure_farm(owner_id,farm_id)
        vals = [_optional_number(theta_vwc,'theta_vwc',0,1),_optional_number(depletion_mm,'depletion_mm',0),_optional_number(ec_ds_m,'ec_ds_m',0),_optional_number(measurement_depth_cm,'measurement_depth_cm',0)]
        if ec_basis not in {None, 'ECw', 'ECe', 'unknown'}:
            raise StorageValidationError('ec_basis must be ECw, ECe, or unknown')
        if measurement_depth_cm is not None and vals[3] == 0:
            raise StorageValidationError('measurement_depth_cm must be > 0')
        obs_id, now = _id(), _now()
        with self.db.connect() as conn:
            conn.execute('INSERT INTO soil_observations(id,owner_id,farm_id,observed_at,theta_vwc,depletion_mm,ec_ds_m,measurement_depth_cm,sensor_or_method,notes,created_at,ec_basis) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                         (obs_id,owner_id,farm_id,_required_text(observed_at,'observed_at'),*vals,sensor_or_method,notes,now,ec_basis))
            self._audit(conn,owner_id,farm_id,'soil.observation_recorded',obs_id,{})
        return self._get_child(owner_id,obs_id,'soil_observations','Soil observation not found')

    def list_soil_observations(self, owner_id: str, farm_id: str, *, limit=100) -> list[dict]:
        self._ensure_farm(owner_id,farm_id)
        with self.db.connect() as conn:
            rows=conn.execute('SELECT * FROM soil_observations WHERE owner_id=? AND farm_id=? ORDER BY observed_at DESC LIMIT ?', (owner_id,farm_id,self._limit(limit))).fetchall()
        return [dict(r) for r in rows]

    def save_irrigation_plan(self, owner_id: str, farm_id: str, start_date: str, end_date: str, inputs: dict, results: dict, *, assumptions=None, status='proposed') -> dict:
        self._ensure_farm(owner_id,farm_id)
        if status not in {'proposed','accepted','completed','cancelled','superseded'}:
            raise StorageValidationError('Invalid plan status')
        if end_date < start_date:
            raise StorageValidationError('end_date must not precede start_date')
        plan_id, now = _id(), _now()
        with self.db.connect() as conn:
            conn.execute('INSERT INTO irrigation_plans(id,owner_id,farm_id,created_at,start_date,end_date,status,inputs_json,results_json,assumptions_json) VALUES(?,?,?,?,?,?,?,?::jsonb,?::jsonb,?::jsonb)',
                         (plan_id,owner_id,farm_id,now,start_date,end_date,status,_json(inputs),_json(results),_json(assumptions or {})))
            self._audit(conn,owner_id,farm_id,'irrigation_plan.created',plan_id,{'status':status})
        return self.get_irrigation_plan(owner_id,plan_id)

    def get_irrigation_plan(self, owner_id: str, plan_id: str) -> dict:
        with self.db.connect() as conn:
            row=conn.execute('SELECT * FROM irrigation_plans WHERE owner_id=? AND id=?',(owner_id,plan_id)).fetchone()
        if row is None:
            raise StorageNotFoundError('Irrigation plan not found')
        item=dict(row)
        for key in ('inputs_json','results_json','assumptions_json'):
            value = item.pop(key)
            item[key[:-5]] = json.loads(value) if isinstance(value, str) else value
        return item

    def list_irrigation_plans(self, owner_id: str, farm_id: str, *, limit=50) -> list[dict]:
        self._ensure_farm(owner_id,farm_id)
        with self.db.connect() as conn:
            ids=conn.execute('SELECT id FROM irrigation_plans WHERE owner_id=? AND farm_id=? ORDER BY created_at DESC LIMIT ?', (owner_id,farm_id,self._limit(limit))).fetchall()
        return [self.get_irrigation_plan(owner_id,r['id']) for r in ids]

    def update_plan_status(self, owner_id: str, plan_id: str, status: str) -> dict:
        if status not in {'proposed','accepted','completed','cancelled','superseded'}:
            raise StorageValidationError('Invalid plan status')
        with self.db.connect() as conn:
            cur=conn.execute('UPDATE irrigation_plans SET status=? WHERE owner_id=? AND id=?',(status,owner_id,plan_id))
            if cur.rowcount != 1:
                raise StorageNotFoundError('Irrigation plan not found')
            row=conn.execute('SELECT farm_id FROM irrigation_plans WHERE owner_id=? AND id=?',(owner_id,plan_id)).fetchone()
            self._audit(conn,owner_id,row['farm_id'],'irrigation_plan.status_changed',plan_id,{'status':status})
        return self.get_irrigation_plan(owner_id,plan_id)

    def history_summary(self, owner_id: str, farm_id: str) -> dict:
        self._ensure_farm(owner_id,farm_id)
        with self.db.connect() as conn:
            irrigation=conn.execute('SELECT COUNT(*) n, COALESCE(SUM(volume_liters),0) liters, MAX(occurred_at) latest FROM irrigation_events WHERE owner_id=? AND farm_id=?',(owner_id,farm_id)).fetchone()
            soil=conn.execute('SELECT COUNT(*) n, MAX(observed_at) latest FROM soil_observations WHERE owner_id=? AND farm_id=?',(owner_id,farm_id)).fetchone()
            plans=conn.execute('SELECT COUNT(*) n FROM irrigation_plans WHERE owner_id=? AND farm_id=?',(owner_id,farm_id)).fetchone()
        return {'irrigation_event_count':irrigation['n'],'recorded_irrigation_volume_liters':irrigation['liters'],'latest_irrigation_at':irrigation['latest'],'soil_observation_count':soil['n'],'latest_soil_observation_at':soil['latest'],'irrigation_plan_count':plans['n']}

    def _ensure_farm(self, owner_id, farm_id):
        with self.db.connect() as conn:
            row=conn.execute('SELECT 1 FROM farms WHERE owner_id=? AND id=? AND archived_at IS NULL',(owner_id,farm_id)).fetchone()
        if row is None:
            raise StorageNotFoundError('Farm not found')

    def _get_child(self, owner_id, item_id, table, message):
        if table not in {'irrigation_events','soil_observations'}:
            raise ValueError('Unsupported table')
        with self.db.connect() as conn:
            row=conn.execute(f'SELECT * FROM {table} WHERE owner_id=? AND id=?',(owner_id,item_id)).fetchone()
        if row is None: raise StorageNotFoundError(message)
        return dict(row)

    @staticmethod
    def _limit(value):
        if isinstance(value,bool) or not isinstance(value,int) or value<1 or value>1000:
            raise StorageValidationError('limit must be an integer between 1 and 1000')
        return value

    @staticmethod
    def _farm_dict(row):
        item=dict(row); value=item.pop('profile_json'); item['profile']=json.loads(value) if isinstance(value, str) else value; return item

    @staticmethod
    def _audit(conn, owner_id, farm_id, event_type, entity_id, details):
        conn.execute('INSERT INTO audit_events(owner_id,farm_id,event_type,entity_id,details_json,occurred_at) VALUES(?,?,?,?,?::jsonb,?)',
                     (owner_id,farm_id,event_type,entity_id,_json(details),_now()))
