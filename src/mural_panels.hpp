#pragma once

#include "core/mural.hpp"
#include "stage.hpp"

namespace dagon {

// The Monolith's broken image. The stones speak to it first: a light runs along it from the water's side, and only if
// it gets all the way across does the press go on to the stones' own rule.
class MuralPanels : public Stage {
	GDCLASS(MuralPanels, Stage)

public:
	void _ready() override;
	void _physics_process(double p_delta) override;

	// From a glyph stone, with its id.
	void press(const godot::StringName &p_id);
	void restore_whole();
	bool is_whole() const { return rule_.is_whole(); }
	bool is_fixed() const { return rule_.is_fixed(); }
	int get_first_break() const { return static_cast<int>(rule_.first_break()); }
	int get_turns(int p_panel) const { return rule_.turns(static_cast<std::size_t>(p_panel)); }
	bool is_running() const { return run_ > 0.0f; }

protected:
	static void _bind_methods();

private:
	void on_used(const godot::StringName &p_id);
	void show_panels();

	core::Mural rule_;
	float angles_[3] = { 0.0f, 0.0f, 0.0f };
	float run_ = 0.0f;
	int broken_at_ = 0;
	int misses_ = 0;
};

} // namespace dagon
