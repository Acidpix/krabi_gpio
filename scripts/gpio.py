#!/usr/bin/env python3
# sudo apt-get install python3-gpiod
# pip install gpiod
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool
import gpiod
from gpiod.line import Direction, Value, Bias

# BOARD 38 -> BCM 20  (tirette)
tirette_chan = 20
GPIO_CHIP = "/dev/gpiochip4"  # Pi 5: 40-pin header is on gpiochip4 (pinctrl-rp1)

# "Inserted" is only published once the contact has been stable for this long: a bounce at
# insertion (in / out / in) must not look like "inserted then removed", which starts the match.
# "Removed" is published at once.
INSERTED_STABLE_S = 1.0

class TiretteNode(Node):
    def __init__(self):
        super().__init__('tirette_node')
        self.publisher = self.create_publisher(Bool, 'tirette', 10)
        self.timer = self.create_timer(0.1, self.publish_tirette_value)
        self._chip = gpiod.Chip(GPIO_CHIP)
        self._last_value = True  # default: not inserted (pull-up = high)
        self._inserted_since = None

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
            pass  # pin busy, republish last known value

        now = time.monotonic()
        if self._last_value:
            self._inserted_since = None
        elif self._inserted_since is None:
            self._inserted_since = now

        msg = Bool()
        msg.data = self._inserted_since is None or now - self._inserted_since < INSERTED_STABLE_S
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
