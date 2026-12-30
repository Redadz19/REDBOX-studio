import obsws_python as obs


class ObsController:
    """OBS Studio controller using the OBS WebSocket v5 protocol."""

    def __init__(self):
        self.client = None

    @property
    def connected(self):
        return self.client is not None

    def connect(self, host, port, password):
        client = obs.ReqClient(host=host, port=port, password=password, timeout=8)
        client.get_version()
        self.client = client

    def disconnect(self):
        self.client = None

    def _require(self):
        if self.client is None:
            raise RuntimeError("Connect to OBS Studio first.")
        return self.client

    def get_scenes(self):
        return [s["sceneName"] for s in self._require().get_scene_list().scenes]

    def get_current_scene(self):
        return self._require().get_scene_list().current_program_scene_name

    def set_scene(self, name):
        self._require().set_current_program_scene(name)

    def get_scene_items(self, scene_name):
        return self._require().get_scene_item_list(scene_name).scene_items

    def remove_scene_item(self, scene_name, item_id):
        self._require().remove_scene_item(scene_name, item_id)

    def add_input(self, scene_name, name, kind, settings):
        # obsws-python 1.7.x create_input() does not accept the optional
        # scene_item_enabled keyword. OBS creates the scene item enabled by
        # default, so use the compatible four-argument call.
        return self._require().create_input(scene_name, name, kind, settings)

    def get_inputs(self):
        return self._require().get_input_list().inputs

    def set_input_mute(self, name, muted):
        self._require().set_input_mute(name, muted)

    def set_input_volume(self, name, multiplier):
        self._require().set_input_volume(name, multiplier)

    def get_screenshot(self, source_name, width=960):
        return self._require().get_source_screenshot(
            source_name, image_format="png", image_width=width
        ).image_data

    def get_transitions(self):
        return self._require().get_scene_transition_list().transitions

    def set_transition(self, name):
        self._require().set_current_scene_transition(name)

    def get_output_status(self):
        client = self._require()
        return {
            "streaming": bool(client.get_stream_status().output_active),
            "recording": bool(client.get_record_status().output_active),
        }

    def start_stream(self):
        self._require().start_stream()

    def stop_stream(self):
        self._require().stop_stream()

    def start_record(self):
        self._require().start_record()

    def stop_record(self):
        self._require().stop_record()
