import obsws_python as obs

class ObsController:
    """Thin controller for OBS Studio via its built-in WebSocket v5 server."""
    def __init__(self):
        self.client = None

    def connect(self, host, port, password):
        self.client = obs.ReqClient(host=host, port=port, password=password, timeout=5)
        self.client.get_version()

    def _require(self):
        if self.client is None:
            raise RuntimeError("Connect to OBS Studio first.")

    def get_scenes(self):
        self._require()
        return [scene["sceneName"] for scene in self.client.get_scene_list().scenes]

    def set_scene(self, name):
        self._require()
        self.client.set_current_program_scene(name)

    def stream_active(self):
        self._require()
        return self.client.get_stream_status().output_active

    def start_stream(self):
        self._require(); self.client.start_stream()

    def stop_stream(self):
        self._require(); self.client.stop_stream()

    def record_active(self):
        self._require()
        return self.client.get_record_status().output_active

    def start_record(self):
        self._require(); self.client.start_record()

    def stop_record(self):
        self._require(); self.client.stop_record()
