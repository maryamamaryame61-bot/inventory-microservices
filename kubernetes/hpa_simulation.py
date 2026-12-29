import math

replicas = 3
cpu_request = 200
target = 70

def calculate_replicas(cpu_usage):
    utilization = cpu_usage / cpu_request * 100
    desired = math.ceil(replicas * utilization / target)
    desired = max(1, min(6, desired))

    print("CPU usage :", cpu_usage, "m")
    print("CPU utilization :", utilization, "%")
    print("Current replicas :", replicas)
    print("Desired replicas :", desired)
    print("------------------------")

print("Situation normale")
calculate_replicas(40)

print("Flash Sale")
calculate_replicas(180)
