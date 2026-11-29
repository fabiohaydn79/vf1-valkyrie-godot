extends Node3D
## VF-1J Valkyrie Interactive Transformation Controller
## Scrubs and smoothly interpolates between Fighter (0.0), GERWALK (0.5), and Battroid (1.0).

enum Mode { FIGHTER, GERWALK, BATTROID }

@export var transition_speed: float = 0.85
@export var orbit_sensitivity: float = 0.008
@export var zoom_speed: float = 0.45

var _anim_player: AnimationPlayer
var _anim_name: String = ""
var _anim_length: float = 4.0
var _current_ratio: float = 0.0
var _target_ratio: float = 0.0
var _is_scrubbing: bool = false

var _orbit_yaw: float = 0.65
var _orbit_pitch: float = -0.32
var _orbit_distance: float = 5.4
var _dragging: bool = false

@onready var _camera_pivot: Node3D = $CameraPivot
@onready var _camera: Camera3D = $CameraPivot/Camera3D
@onready var _model_container: Node3D = $ValkyrieAnchor
@onready var _mode_label: Label = $UI/Panel/VBox/ModeLabel
@onready var _slider: HSlider = $UI/Panel/VBox/TransformSlider


func _ready() -> void:
	_setup_model_animation()
	_update_camera()
	_update_ui_label()


func _setup_model_animation() -> void:
	_anim_player = _find_animation_player(_model_container)
	if _anim_player == null:
		push_warning("VF-1J: AnimationPlayer not found inside loaded GLB.")
		return

	var list := _anim_player.get_animation_list()
	if list.is_empty():
		push_warning("VF-1J: No animations found in GLB.")
		return

	_anim_name = list[0]
	var anim := _anim_player.get_animation(_anim_name)
	_anim_length = maxf(anim.length, 0.01)
	print("VF-1J Loaded animation '%s' | length=%.2fs | tracks=%d | total_anims=%d" % [_anim_name, _anim_length, anim.get_track_count(), list.size()])

	# Pause playback and drive exact time via seek() for deterministic mode blending
	_anim_player.play(_anim_name)
	_anim_player.speed_scale = 0.0
	_apply_transform_ratio(0.0)


func _find_animation_player(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node
	for child in node.get_children():
		var found := _find_animation_player(child)
		if found:
			return found
	return null


func _process(delta: float) -> void:
	if _anim_player == null:
		return

	if not _is_scrubbing and not is_equal_approx(_current_ratio, _target_ratio):
		_current_ratio = move_toward(_current_ratio, _target_ratio, transition_speed * delta)
		_apply_transform_ratio(_current_ratio)
		if _slider:
			_slider.set_value_no_signal(_current_ratio * 100.0)
		_update_ui_label()


func _apply_transform_ratio(ratio: float) -> void:
	if _anim_player and _anim_name != "":
		var clamped := clampf(ratio, 0.0, 1.0)
		_anim_player.seek(clamped * _anim_length, true)


func set_mode(mode: Mode) -> void:
	_is_scrubbing = false
	match mode:
		Mode.FIGHTER:
			_target_ratio = 0.0
		Mode.GERWALK:
			_target_ratio = 0.5
		Mode.BATTROID:
			_target_ratio = 1.0
	_update_ui_label()


func _update_ui_label() -> void:
	if _mode_label == null:
		return
	var state_text := "TRANSITIONING"
	if _current_ratio < 0.05:
		state_text = "FIGHTER MODE"
	elif absf(_current_ratio - 0.5) < 0.05:
		state_text = "GERWALK MODE"
	elif _current_ratio > 0.95:
		state_text = "BATTROID MODE"
	_mode_label.text = "VF-1J VALKYRIE — %s (%d%%)" % [state_text, int(_current_ratio * 100.0)]


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1:
				set_mode(Mode.FIGHTER)
			KEY_2:
				set_mode(Mode.GERWALK)
			KEY_3:
				set_mode(Mode.BATTROID)
			KEY_R:
				_orbit_yaw = 0.65
				_orbit_pitch = -0.32
				_orbit_distance = 5.4
				_update_camera()

	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_orbit_distance = maxf(2.2, _orbit_distance - zoom_speed)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_orbit_distance = minf(12.0, _orbit_distance + zoom_speed)
			_update_camera()

	if event is InputEventMouseMotion and _dragging:
		_orbit_yaw -= event.relative.x * orbit_sensitivity
		_orbit_pitch = clampf(_orbit_pitch - event.relative.y * orbit_sensitivity, -1.35, 0.45)
		_update_camera()


func _update_camera() -> void:
	if _camera_pivot == null or _camera == null:
		return
	_camera_pivot.rotation = Vector3(_orbit_pitch, _orbit_yaw, 0.0)
	_camera.position = Vector3(0.0, 0.0, _orbit_distance)


# UI Signal Callbacks
func _on_fighter_pressed() -> void:
	set_mode(Mode.FIGHTER)


func _on_gerwalk_pressed() -> void:
	set_mode(Mode.GERWALK)


func _on_battroid_pressed() -> void:
	set_mode(Mode.BATTROID)


func _on_slider_changed(value: float) -> void:
	_is_scrubbing = true
	_current_ratio = value / 100.0
	_target_ratio = _current_ratio
	_apply_transform_ratio(_current_ratio)
	_update_ui_label()
