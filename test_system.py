# test_system.py
from scheduler_agent import SchedulingAgent
from datetime import datetime, time, timedelta

def run_tests():
    agent = SchedulingAgent()
    now = datetime.now()
    # test 1: schedule a free event
    req1 = {
        'id': 'T1',
        'club': 'Tech_Club',
        'title': 'Python Workshop',
        'start': datetime.combine(now.date(), time(10,0)),
        'end': datetime.combine(now.date(), time(12,0)),
        'venue': 'Seminar_Hall_B',
        'expected_attendance': 50,
        'layout':'theatre',
        'resources': []
    }
    r1 = agent.process_request(req1, visualize=False)
    assert r1['decision']=='APPROVE', "Test1 failed: should approve"
    print("Test1 passed: approved event scheduled.")

    # test 2: conflicting event same venue overlapping -> A* alternatives returned
    req2 = {
        'id': 'T2',
        'club': 'Drama_Club',
        'title': 'Drama Practice',
        'start': datetime.combine(now.date(), time(11,0)),
        'end': datetime.combine(now.date(), time(13,0)),
        'venue': 'Seminar_Hall_B',
        'expected_attendance': 30,
        'layout':'theatre',
        'resources': []
    }
    r2 = agent.process_request(req2, visualize=True)
    assert r2['decision']=='REJECT', "Test2 failed: should be rejected due conflict"
    assert 'visualization_data' in r2, "Test2 failed: visualization_data missing"
    print("Test2 passed: conflict detected and visualization data produced.")

if __name__ == "__main__":
    run_tests()
    print("All tests completed.")
