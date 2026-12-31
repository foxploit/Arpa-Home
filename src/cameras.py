from pytapo import Tapo

class Tapo_Camera:
  def __init__(self, host: str, password: str):
    self.host             = host
    self.password         = password
    self.privacy          = False
    self.person           = False
    self.motion           = False
    self.alarm            = False
    self.c: Tapo | None   = None

  def connect(self) -> None:
    try:
      self.c = Tapo(self.host, "admin", self.password, retryStok=False)  # * c -> connection
    except Exception as e:
      raise ConnectionError(f"[-] The Camera {self.host} can not be connected -> Error: {e}")  # TODO Anadir esto a los logs

  def check_c_status(self):
    if self.c is None:
      raise ConnectionError(f"[-] Camera {self.host} is not connected")  # TODO Anadir esto a los logs

  def check_f_status(self, function: str) -> bool:
    function = function.lower()
    match function:
      case "privacy":
        response = self.c.getPrivacyMode()      # type: ignore
      case "person":
        response = self.c.getPersonDetection()  # type: ignore
      case "motion":
        response = self.c.getMotionDetection()  # type: ignore
      case "alarm":
        response = self.c.getAlarm()            # type: ignore
      case _:
        raise ValueError(f"Unknown function: {function}")

    enabled = response["enabled"] == "on"
    setattr(self, function, enabled)
    return enabled

  def set_f_value(self, function: str, value: bool = False):
    match function.lower():
      case "privacy":
        self.c.setPrivacyMode(value)      # type: ignore
      case "person":
        self.c.setPersonDetection(value)  # type: ignore
      case "motion":
        self.c.setMotionDetection(value)  # type: ignore
      case "alarm":
        self.c.setAlarm(value)            # type: ignore
      case _:
        raise ValueError(f"Unknown function: {function}")
