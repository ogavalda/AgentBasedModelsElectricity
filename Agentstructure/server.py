from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.modules import CanvasGrid, ChartModule, TextElement
from mesa.visualization.UserParam import Slider

from Agentstructure.model_v8 import Mercat


class HappyElement(TextElement):
    """
    Display a text count of how many happy agents there are.
    """

    def __init__(self):
        pass

    def render(self, model):
        return "Fraccio PV installations: " + str((model.pv+model.centralpv)/model.schedule.get_agent_count())


def schelling_draw(agent):
    """
    Portrayal Method for canvas
    """
    if agent is None:
        return
    portrayal = {}

    if  (agent.riquesa<=1):
        portrayal["Shape"]="circle"
        portrayal["Color"] ="red"
        portrayal["Filled"]="true"
        portrayal["Layer"]=0
        portrayal["r"]=0.5
        if (agent.type == 1) :
                    portrayal["Shape"]="circle"
                    portrayal["Color"] ="orange"
                    portrayal["Filled"]="true"
                    portrayal["Layer"]=1
                    portrayal["r"]=0.1
        
    elif (agent.riquesa>1): 
        portrayal["Shape"]="circle"
        portrayal["Filled"]="true"
        portrayal["Color"] ="blue"
        portrayal["Layer"]=0
        portrayal["r"]=0.5
        if (agent.type == 1) :
                    portrayal["Shape"]="circle"
                    portrayal["Color"] ="orange"
                    portrayal["Filled"]="true"
                    portrayal["Layer"]=1
                    portrayal["r"]=0.1
    
    return portrayal


happy_element = HappyElement()
canvas_element = CanvasGrid(schelling_draw, 20, 20, 500, 500)
happy_chart = ChartModule([{"Label": "pv", "Color": "Black"}])

model_params = {
    "height": 20,
    "width": 20,
    "incomePV": Slider("slider", "IncomePV", 0.2, 0.05, 0.5, 0.05),
}

server = ModularServer(
    Mercat, [canvas_element, happy_element, happy_chart], "Fotovoltaica", model_params)
