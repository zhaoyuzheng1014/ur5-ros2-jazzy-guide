"""Explicitly authorized UR5 wrist_3 +1 degree and return; no retries."""
import argparse
import json
import math
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from control_msgs.msg import JointTolerance
from controller_manager_msgs.srv import ListControllers, SwitchController
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, qos_profile_sensor_data
from sensor_msgs.msg import JointState
from std_msgs.msg import Bool
from trajectory_msgs.msg import JointTrajectoryPoint
from ur_dashboard_msgs.msg import RobotMode, SafetyMode

NAMES = ['shoulder_pan_joint', 'shoulder_lift_joint', 'elbow_joint',
         'wrist_1_joint', 'wrist_2_joint', 'wrist_3_joint']
CONTROLLER = 'scaled_joint_trajectory_controller'


class Check(Node):
    def __init__(self):
        super().__init__('ur5_authorized_wrist_check')
        self.state = None
        self.stamp = 0.0
        self.program = None
        self.robot_mode = None
        self.safety_mode = None
        self.events = []
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(JointState, '/joint_states', self.joints,
                                 qos_profile_sensor_data)
        self.create_subscription(Bool, '/io_and_status_controller/robot_program_running',
                                 lambda m: setattr(self, 'program', m.data), latched)
        self.create_subscription(RobotMode, '/io_and_status_controller/robot_mode',
                                 lambda m: setattr(self, 'robot_mode', m.mode), latched)
        self.create_subscription(SafetyMode, '/io_and_status_controller/safety_mode',
                                 lambda m: setattr(self, 'safety_mode', m.mode), latched)
        self.switch = self.create_client(SwitchController, '/controller_manager/switch_controller')
        self.list = self.create_client(ListControllers, '/controller_manager/list_controllers')
        self.action = ActionClient(self, FollowJointTrajectory,
                                  '/' + CONTROLLER + '/follow_joint_trajectory')

    def log(self, event, **values):
        row = dict(event=event, wall_time=time.time(), **values)
        self.events.append(row)
        print(json.dumps(row), flush=True)

    def joints(self, msg):
        values = dict(zip(msg.name, msg.position))
        if all(n in values for n in NAMES):
            self.state = [values[n] for n in NAMES]
            self.stamp = time.monotonic()

    def wait(self, future, seconds=10):
        deadline = time.monotonic() + seconds
        while not future.done() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
        if not future.done():
            raise RuntimeError('ROS operation timed out; no automatic retry')
        return future.result()

    def fresh(self):
        deadline = time.monotonic() + 8
        old = self.stamp
        while self.stamp <= old and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
        if self.state is None or time.monotonic() - self.stamp > 0.5:
            raise RuntimeError('Joint state stale')
        if not all(math.isfinite(x) for x in self.state):
            raise RuntimeError('Nonfinite joints')
        return self.state.copy()

    def safe(self):
        if self.program is not True or self.robot_mode != 7 or self.safety_mode != 1:
            raise RuntimeError(f'Requires RUNNING=7, NORMAL=1, program=true; '
                               f'actual robot_mode={self.robot_mode}, '
                               f'safety_mode={self.safety_mode}, program={self.program}')

    def controllers(self):
        if not self.list.wait_for_service(timeout_sec=5):
            raise RuntimeError('No controller manager')
        return self.wait(self.list.call_async(ListControllers.Request())).controller

    def toggle(self, on):
        if not self.switch.wait_for_service(timeout_sec=5):
            raise RuntimeError('No controller switch service')
        req = SwitchController.Request()
        req.activate_controllers = [CONTROLLER] if on else []
        req.deactivate_controllers = [] if on else [CONTROLLER]
        req.strictness = SwitchController.Request.STRICT
        req.timeout.sec = 5
        reply = self.wait(self.switch.call_async(req))
        self.log('controller_switch', active=on, ok=reply.ok)
        if not reply.ok:
            raise RuntimeError('Controller switch rejected')

    def move(self, target, label):
        start = self.fresh()
        self.safe()
        if max(abs(a-b) for a, b in zip(start, target)) > math.radians(1.2):
            raise RuntimeError('Requested step exceeds 1.2 degrees')
        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = NAMES
        for positions, seconds in [(start, 1), (target, 7)]:
            p = JointTrajectoryPoint()
            p.positions = positions
            p.velocities = [0.0] * 6
            p.accelerations = [0.0] * 6
            p.time_from_start.sec = seconds
            goal.trajectory.points.append(p)
        goal.path_tolerance = [JointTolerance(name=n, position=0.02) for n in NAMES]
        goal.goal_tolerance = [JointTolerance(name=n, position=0.003) for n in NAMES]
        goal.goal_time_tolerance.sec = 5
        if not self.action.wait_for_server(timeout_sec=5):
            raise RuntimeError('Trajectory action unavailable')
        handle = self.wait(self.action.send_goal_async(goal))
        if not handle.accepted:
            raise RuntimeError('Trajectory rejected')
        self.log('goal_accepted', phase=label, start=start, target=target)
        future = handle.get_result_async()
        deadline = time.monotonic() + 60
        try:
            while not future.done():
                rclpy.spin_once(self, timeout_sec=0.05)
                self.safe()
                if time.monotonic() - self.stamp > 0.5:
                    raise RuntimeError('Joint states stopped during trajectory')
                if time.monotonic() > deadline:
                    raise RuntimeError('Trajectory timeout')
                for i, (a, b) in enumerate(zip(self.state, start)):
                    if abs(a-b) > (math.radians(1.5) if i == 5 else 0.01):
                        raise RuntimeError('Unexpected joint displacement')
            result = future.result()
            if result.status != GoalStatus.STATUS_SUCCEEDED or result.result.error_code != 0:
                raise RuntimeError('Trajectory failed: ' + str(result.result))
        except BaseException:
            self.wait(handle.cancel_goal_async(), seconds=5)
            raise
        measured = self.fresh()
        error = max(abs(a-b) for a, b in zip(measured, target))
        self.log('goal_result', phase=label, measured=measured,
                 max_error_rad=error, status=result.status,
                 error_code=result.result.error_code)
        if error > 0.003:
            raise RuntimeError('Measured endpoint outside tolerance; no return command')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    rclpy.init()
    node = Check()
    activated = False
    ok = False
    try:
        original = node.fresh()
        deadline = time.monotonic() + 5
        while (node.program is None or node.robot_mode is None or node.safety_mode is None) and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.05)
        node.safe()
        controllers = node.controllers()
        conflicts = [c.name for c in controllers if c.state == 'active'
                     and any(interface.split('/')[0] in NAMES for interface in c.claimed_interfaces)]
        if conflicts:
            raise RuntimeError('Command interfaces already claimed: ' + str(conflicts))
        if not any(c.name == CONTROLLER and c.state == 'inactive' for c in controllers):
            raise RuntimeError('Expected inactive trajectory controller')
        node.log('preflight_passed', original=original, execute=args.execute)
        if args.execute:
            node.toggle(True)
            activated = True
            offset = original.copy()
            offset[5] += math.radians(1)
            node.move(offset, 'wrist_plus_one_degree')
            node.move(original, 'return_to_start')
            node.log('test_passed', final=node.fresh())
        ok = True
    except BaseException as exc:
        node.log('test_failed', error=str(exc))
    finally:
        if activated:
            try:
                node.toggle(False)
            except BaseException as exc:
                node.log('deactivation_failed', error=str(exc))
                ok = False
        (Path(__file__).resolve().parent.parent / 'wrist_check_result.json').write_text(
            json.dumps(dict(passed=ok, executed=args.execute, events=node.events), indent=2) + '\n')
        node.destroy_node()
        rclpy.shutdown()
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
