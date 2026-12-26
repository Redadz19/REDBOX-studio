import obsws_python as obs


class ObsController:
    """OBS Studio controller using the OBS WebSocket v5 protocol."""

    def __init__(self):
        self.client = None

    @property
    def connected(self):
        return self.client is not None

    def connect(self, host, port, password):
        client = obs.ReqClient(host=host, port=port, password=password, timeout=5)
        client.get_version()  # Verify the endpoint before replacing the active client.
        self.client = client

    def disconnect(self):
        self.client = None

    def _require(self):
        if self.client is None:
            raise RuntimeError("Connect to OBS Studio first.")
        return self.client

    def get_scenes(self):
        response = self._require().get_scene_list()
        return [scene["sceneName"] for scene in response.scenes]

    def get_current_scene(self):
        response = self._require().get_scene_list()
        return response.current_program_scene_name

    def set_scene(self, name):
        self._require().set_current_program_scene(name)

    def get_scene_items(self, scene_name):
        response = self._require().get_scene_item_list(scene_name)
        return response.scene_items

    def remove_scene_item(self, scene_name, item_id):
        self._require().remove_scene_item(scene_name, item_id)

    def get_output_status(self):
        client = self._require()
        stream = client.get_stream_status()
        record = client.get_record_status()
        return {
            "streaming": bool(stream.output_active),
            "recording": bool(record.output_active),
        }

    def start_stream(self):
        self._require().start_stream()

    def stop_stream(self):
        self._require().stop_stream()

    def start_record(self):
        self._require().start_record()

    def stop_record(self):
        self._require().stop_record()
