import rclpy
from rclpy.node import Node
from std_msgs.msg import Int16

class Listener(Node):                #変更: Nodeクラスを継承したクラスを作成
    def __init__(self):            #オブジェクトができたときに呼ばれる
        super().__init__("listener") #Nodeのオブジェクトとしての初期化
        self.pub = self.create_subscription(Int16, "countup",self.cb, 10)
    def cb(self,msg):
        self.get_logger().info("Listen: %d"%msg.data)

def main():
    rclpy.init()
    node = Listener()
    rclpy.spin(node)
