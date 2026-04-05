#!/usr/bin/env python3
# sudo apt-get install python3-gpiod
# pip install gpiod
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool
import gpiod
from gpiod.line import Direction, Value, Bias

# BOARD 38 -> BCM 20  (tirette) — shared with start_ros.py, polled with try/except
tirette_chan = 20
GPIO_CHIP = "/dev/gpiochip4"  # Pi 5: 40-pin header is on gpiochip4 (pinctrl-rp1)

class TiretteNode(Node):
    def __init__(self):
        super().__init__('tirette_node')
        self.publisher = self.create_publisher(Bool, 'tirette', 10)
        self.timer = self.create_timer(0.1, self.publish_tirette_value)
        self._chip = gpiod.Chip(GPIO_CHIP)
        self._last_value = True  # default: not inserted (pull-up = high)

    def publish_tirette_value(self):
        try:
            with self._chip.request_lines(
                config={tirette_chan: gpiod.LineSettings(
                    direction=Direction.INPUT,
                    bias=Bias.PULL_UP
                )},
                consumer="tirette_node"
            ) as req:
                self._last_value = req.get_value(tirette_chan) == Value.ACTIVE
        except OSError:
            pass  # start_ros.py is holding the pin, republish last known value

        msg = Bool()
        msg.data = self._last_value
        self.publisher.publish(msg)

    def destroy_node(self):
        self._chip.close()
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    tirette_node = TiretteNode()
    try:
        rclpy.spin(tirette_node)
    except KeyboardInterrupt:
        pass
    finally:
        tirette_node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
