import pytest
from jarvis.persistence import Database, FarmRepository, StorageNotFoundError, StorageValidationError

@pytest.fixture
def repo(tmp_path):
    return FarmRepository(Database(tmp_path / 'jarvis.sqlite3'))

def test_farm_persists_across_repository_instances(tmp_path):
    db_path=tmp_path/'persistent.sqlite3'
    r1=FarmRepository(Database(db_path))
    farm=r1.create_farm('user-1','Bam orchard',latitude=29.1,longitude=58.3,crop='date palm',cultivar='Mazafati',profile={'root_depth_m':1.0})
    r2=FarmRepository(Database(db_path))
    loaded=r2.get_farm('user-1',farm['id'])
    assert loaded['profile']['root_depth_m']==1.0
    assert loaded['cultivar']=='Mazafati'

def test_owner_isolation_for_farms_and_events(repo):
    farm=repo.create_farm('alice','Farm A')
    with pytest.raises(StorageNotFoundError): repo.get_farm('bob',farm['id'])
    event=repo.add_irrigation_event('alice',farm['id'],'2026-12-08',volume_liters=1200)
    with pytest.raises(StorageNotFoundError): repo.get_irrigation_event('bob',event['id'])

def test_irrigation_and_soil_history(repo):
    farm=repo.create_farm('u','Orchard')
    repo.add_irrigation_event('u',farm['id'],'2026-12-01',net_depth_mm=8,gross_depth_mm=10,volume_liters=10000)
    repo.add_soil_observation('u',farm['id'],'2026-12-02',theta_vwc=.24,depletion_mm=35,ec_ds_m=2.1,measurement_depth_cm=30)
    summary=repo.history_summary('u',farm['id'])
    assert summary['irrigation_event_count']==1
    assert summary['recorded_irrigation_volume_liters']==10000
    assert summary['soil_observation_count']==1

def test_plan_snapshot_and_status(repo):
    farm=repo.create_farm('u','Orchard')
    plan=repo.save_irrigation_plan('u',farm['id'],'2026-12-08','2026-12-10',{'et0':[4,5]},{'events':[{'day':1,'depth_mm':6}]},assumptions={'kc_source':'literature'})
    assert plan['inputs']['et0']==[4,5]
    updated=repo.update_plan_status('u',plan['id'],'accepted')
    assert updated['status']=='accepted'

def test_rejects_bad_values(repo):
    with pytest.raises(StorageValidationError): repo.create_farm('u','Bad',latitude=120)
    farm=repo.create_farm('u','Good')
    with pytest.raises(StorageValidationError): repo.add_soil_observation('u',farm['id'],'today',theta_vwc=1.5)

def test_archived_farm_hidden(repo):
    farm=repo.create_farm('u','Old')
    repo.archive_farm('u',farm['id'])
    assert repo.list_farms('u')==[]
    assert repo.list_farms('u',include_archived=True)[0]['archived_at'] is not None

def test_db_health(repo):
    assert repo.db.health()=={'ok':True,'integrity':'ok','schema_version':1}
