import math

replicas = 3
cpu_request = 200
target = 70
min_replicas = 1
max_replicas = 6

def simulate(name, cpu_usage):
    utilization = cpu_usage / cpu_request * 100

    desired = math.ceil(replicas * utilization / target)

    desired = max(min_replicas, min(max_replicas, desired))

    print("Situation :", name)
    print("CPU utilisation :", utilization, "%")
    print("Replicas initiales :", replicas)
    print("Replicas recommandees :", desired)
    print("---------------------------")

simulate("Charge normale", 40)
simulate("Flash Sale", 180)
