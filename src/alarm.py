from tinytuya import Device as Tuya

class Alarm:
  def __init__(self, host: str, device_id: str, local_key: str, version: float):
    self.host             = host
    self.device_id        = device_id
    self.key              = local_key
    self.version          = version
    self.is_armed         = False
    self.horn             = False
    self.c: Tuya | None   = None

  def connect(self):
    try:
      self.c = Tuya(self.device_id, self.host, self.key, version=self.version)
      self.c.set_socketPersistent(False)
      self.c.set_socketNODELAY(True)
    except Exception as e:
      raise ConnectionError(f"[-] Alarm {self.host} can not be connected -> Error: {e}")

  def check_c_status(self):
    if self.c is None:
      raise ConnectionError(f"[-] Alarm {self.host} is not connected")

  def check_f_status(self, function: str) -> bool:
    """
      {'dps': {'1': 'disarmed', '2': 0, '3': 10, '4': False, '6': False, '10': True, '12': False, '13': False, '23': 'network_no', '25': False, '27': True, '28': 0, '32': 'normal', '101': 'normal'}}
      - 1: Armed / disarmed
      - 6: Siren
    """
    status = self.c.status()                                                              # type: ignore
    if "dps" not in status:
      raise ConnectionError(f"[-] Alarm {self.host} did not answer -> {status.get('Error')}")
    dps = status["dps"]

    match function:
      case "arm_state":
        self.is_armed = dps["1"] != "disarmed"
        return self.is_armed
      case "horn":
        self.horn = bool(dps["6"])
        return self.horn
      case _:
        raise ValueError(f"Unknown function: {function}")

  def set_f_value(self, function: str, value: bool = False):
    match function:
      case "arm_state":
        self.c.set_value(1, "arm" if value else "disarmed")                               # type: ignore
      case "horn":
        self.c.set_value(6, value)                                                        # type: ignore
      case _:
        raise ValueError(f"Unknown function: {function}")
