
import numpy as np
import cv2
from DataUtils import getTaskNumber, loadTask, loadTaskGT, getScenarioGrounding, getTaskLog, getMissionGoals, matchGoal2Sign
from networkx.readwrite import json_graph
import re
import os
import json


def EvalParsing(outputFolder, rootFolder, env):

    goals = getMissionGoals(rootFolder, env)
    pattern = "^S(?!1b)(0|\d+)$"
    compiledRegex = re.compile(pattern)
    envPath = rootFolder + "E{}/".format(env)

    success = 0
    cnt = 0
    
    for dirpath, dirnames, filenames in os.walk(envPath):
        dirnames = sorted(dirnames)
        for dirname in dirnames:
            if compiledRegex.search(dirname):
                VQAFolder =  os.path.join(envPath, dirname) + "/VQA/"
                if os.path.isdir(VQAFolder):
                    #print(dirname)
                    if os.path.exists(VQAFolder + "parsing_gt.json"):
                        with open(VQAFolder + "parsing_gt.json", 'r') as f:
                            parsingGT = json.load(f)

                        outputPath = outputFolder + "/E{}/{}/".format(env, dirname)
                        if os.path.exists(outputPath + "parsing.json"):
                            with open(outputPath + "parsing.json", 'r') as f:
                                parsingPred = json.load(f)

                            
                            #print(parsingGT, parsingPred)
                            for goal in goals:
                                gtDir = None
                                gtMatch = None
                                predDir = None
                                predMatch = None
                                for sign in parsingGT:                                    
                                    res, match  = matchGoal2Sign(goal, sign)
                                    if res:
                                        gtDir = sign[match]
                                        gtMatch = match
                                        #print(gtMatch, gtDir)
                                for sign in parsingPred:
                                    res, match  = matchGoal2Sign(goal, sign)
                                    if res:
                                        predDir = sign[match]
                                        predMatch = match
                                        #print(predMatch, predDir)
                                if gtDir:
                                    cnt +=1
                                if gtDir and predDir:
                                    if gtDir == predDir:
                                        success +=1
                                        #print(goal, gtMatch, predMatch)

    #print("{}/{}".format(success, cnt))                                   
    return success, cnt



def EvalGroundingScenarios(projectFolder, rootFolder, env):

    success = 0
    total = 0
    grounding = {} 
    taskNum = getTaskNumber(rootFolder, env)
    for t in range(1, taskNum + 1):
        mission = []
        task = loadTask(rootFolder, env, t)
        G = json_graph.node_link_graph(task["graph"])
        destination = task["destination"].replace("\\", " ").replace("/", " ")
        GT = loadTaskGT(rootFolder, env, t)
        #print(GT["GT"])
        
        for anno in GT:
            for scenario, value in anno.items():

                scenario = int(scenario)
                if G.has_node(scenario):
                    
                    if "type" in G.nodes[scenario] and G.nodes[scenario]["type"] == "terminal":
                        if  "name" in G.nodes[scenario]  and destination == G.nodes[scenario]["name"]:
                            continue
                                        
                    answer = getScenarioGrounding(projectFolder, env, scenario, destination)

                    if (scenario, destination) in grounding:
                        continue

                    grounding[(scenario, destination)] = 1
                    if value == answer:
                        success += 1
                total += 1

    #print("{}/{}".format(success, total))

    return success, total


def EvalTaskScenarios(projectFolder, rootFolder, env):

    missions = []

    taskNum = getTaskNumber(rootFolder, env)
    for t in range(1, taskNum + 1):
        mission = []
        task = loadTask(rootFolder, env, t)
        destination = task["destination"].replace("\\", " ").replace("/", " ")
        GT = loadTaskGT(rootFolder, env, t)
        #print(GT["GT"])
        for anno in GT:
            for scenario, value in anno.items():
                #print(scenario)
                #print(f"Key: {scenario}, Value: {value}")
                answer = getScenarioGrounding(projectFolder, env, scenario, destination)
                
                if value == answer:
                    mission.append(True)
                else:
                    mission.append(False)
                #print(destination, scenario, value, answer, value == answer)

        missions.append(mission)

    return missions

def EvalTasks(projectFolder, rootFolder, env):

    missions = []
    success = 0
    
    taskNum = getTaskNumber(rootFolder, env)
    for t in range(1, taskNum + 1):

        
        task = loadTask(rootFolder, env, t)
        destination = task["destination"].replace("\\", " ").replace("/", " ")
        GT = loadTaskGT(rootFolder, env, t)
        taskLog = getTaskLog(projectFolder, env, t)
        if taskLog is None:
            continue
        

        lastNode = list(taskLog[-1].keys())
        lastAction = list(taskLog[-1].values())
        if len(lastNode):
            if int(lastNode[0]) == task["endID"] and lastAction[0] == "done":
                #print("success")
                success += 1

    #print("{}/{}".format(success, taskNum))

    return success, taskNum

       

def getStrictSuccessMissions(missions):

    success = 0

    for mission in missions:

        result = all(item is True for item in mission)
        if result:
            success += 1

    #print("{}/{}".format(success, len(missions)))
    return success, len(missions)


def getSuccessMissions(missions):

    success = 0

    for mission in missions:

        result = all(item is True for item in mission)
        if result:
            success += 1

    print("{}/{}".format(success, len(missions)))

def getVQAAccuracy(missions):

    success = 0
    for mission in missions:
        for s in mission:
            if s:
                success += 1

    print("{}/{}".format(success, sum(len(mission) for mission in missions)))

    return success, sum(len(mission) for mission in missions)


def main():


    rootFolder = "/home//Data/"
    projectFolder = "/home/SiGNgapore/Scripts/your-Algorithm/"

    totalTaskNum = 0
    totalScenarioNum = 0
    totalParsingNum = 0
    success1Tot = 0
    success2Tot = 0
    success3Tot = 0
    success4Tot = 0

    for env in range(1, 8):
        missions = EvalTaskScenarios(projectFolder, rootFolder, env)
        success1, totNum = getStrictSuccessMissions(missions)
        success2, total = EvalGroundingScenarios(projectFolder, rootFolder, env)
        success3, taskNum = EvalTasks(projectFolder, rootFolder, env)
        success4, parsingNum = EvalParsing(projectFolder, rootFolder, env)

        print("E{} & {}/{} & {}/{} &{}/{} & {}/{}\\\\ \\midrule".format(env, success3, taskNum, success1, totNum, success2, total, success4, parsingNum))
        totalTaskNum += taskNum
        totalScenarioNum += total
        totalParsingNum += parsingNum
        success1Tot += success1
        success2Tot += success2
        success3Tot += success3
        success4Tot += success4

    print("total & {}/{} & {}/{} &{}/{} & {}/{}\\\\ \\midrule".format(success3Tot, totalTaskNum, success1Tot, totalTaskNum, success2Tot, totalScenarioNum, success4Tot, totalParsingNum))

if __name__ == "__main__":
    main()