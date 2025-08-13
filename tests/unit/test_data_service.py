from services.data_service import DataService

def test_get_data():
    ds = DataService()
    assert isinstance(ds.get_data(), list)
