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
        return "Fraccio PV installations: " + str((model.pvnum)/model.schedule.get_agent_count())


def schelling_draw(agent):
    """
    Portrayal Method for canvas
    """
    if agent is None:
        return
    portrayal = {}

    portrayal["Shape"] = "circle"

    if  (agent.type==1):
        portrayal["Color"] ="red"
        portrayal["Filled"]="true"
        portrayal["Layer"]=0
        portrayal["r"]=agent.riquesa/5

        
    elif (agent.type==0): 
        portrayal["Filled"]="true"
        portrayal["Color"] ="blue"
        portrayal["Layer"]=0
        portrayal["r"]=agent.riquesa/5   
        
        """if (agent.riquesa<0.5):
            portrayal["r"]=0.2
        else:
            portrayal["r"]=0.5"""
        
    
    return portrayal


happy_element = HappyElement()
canvas_element = CanvasGrid(schelling_draw, 4, 4, 500, 500)
happy_chart = ChartModule([{"Label": "pvnum", "Color": "Black"}])
model_params = {
    "height": 4,
    "width": 4,
    "density1": 0.7,
    "density2": 0.8,
    "centralpv": Slider("CentralPV", 0, 0, 30, 3),
    "increaseprice": Slider("increaseprice", 0.05, 0, 0.1, 0.01),
    "incomePV": Slider("IncomePV", 0.2, 0.05, 0.5, 0.05),
    "costmarket":0.03,
    "elasticity": Slider("elasticity", -0.2, -0.1 , -1, -0.1)
}

server = ModularServer(
    Mercat, [canvas_element, happy_element, happy_chart], "Fotovoltaica", model_params)
