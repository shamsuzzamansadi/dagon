// The rules of the journey's five problems, each with its wrong answers and the way back from them.
#include "core/channels.hpp"
#include "core/counterpoise.hpp"
#include "core/mural.hpp"
#include "core/procession.hpp"
#include "core/rigging.hpp"

#include "doctest.h"

#include <set>
#include <tuple>
#include <vector>

using namespace dagon::core;

TEST_CASE("only the foot, dragged low, sends the spar's head across the gully") {
	struct Row {
		Lead lead;
		Tie tie;
		Spar spar;
	};
	for (const Row row : { Row{ Lead::High, Tie::Head, Spar::ThrownBack }, Row{ Lead::Low, Tie::Head, Spar::ThrownBack }, Row{ Lead::High, Tie::Foot, Spar::FootHoisted }, Row{ Lead::Low, Tie::Foot, Spar::Across } }) {
		Rigging rig;
		rig.lead(row.lead);
		rig.tie(row.tie);
		CHECK(rig.release());
		CHECK(rig.spar() == row.spar);
	}
}

TEST_CASE("re-rigging eases a hull that is down, and a spar that is across stays there") {
	Rigging rig;
	CHECK(rig.release());
	CHECK_FALSE(rig.release());
	CHECK(rig.tie(Tie::Foot));
	CHECK(rig.spar() == Spar::Standing);
	CHECK_FALSE(rig.is_released());
	CHECK_FALSE(rig.tie(Tie::Foot));
	rig.lead(Lead::Low);
	rig.release();
	CHECK_FALSE(rig.ease());
	CHECK_FALSE(rig.lead(Lead::High));
	CHECK(rig.is_across());
}

TEST_CASE("the near stone alone never opens the way, wherever it lies") {
	Counterpoise beam;
	CHECK(beam.tilt() == Tilt::RightDown);
	CHECK(beam.drop_near());
	CHECK(beam.tilt() == Tilt::LeftDown);
	CHECK(beam.push_near(1));
	CHECK(beam.tilt() == Tilt::Level);
	CHECK(beam.push_near(1));
	CHECK(beam.tilt() == Tilt::RightDown);
	CHECK_FALSE(beam.is_open());
	CHECK_FALSE(beam.push_near(1));
	CHECK(beam.push_near(-1));
	CHECK(beam.push_near(-1));
	CHECK(beam.tilt() == Tilt::LeftDown);
}

TEST_CASE("both stones at the right end open it, for good") {
	Counterpoise beam;
	beam.drop_near();
	beam.drop_far();
	CHECK(beam.tilt() == Tilt::Level);
	CHECK_FALSE(beam.is_open());
	beam.push_near(1);
	CHECK(beam.tilt() == Tilt::RightDown);
	CHECK_FALSE(beam.is_open());
	beam.push_near(1);
	CHECK(beam.is_open());
	beam.push_near(-1);
	CHECK(beam.is_open());
}

TEST_CASE("from every place the stones can reach, every other can still be reached") {
	using State = std::tuple<int, int>;
	const auto key = [](const Counterpoise &p_beam) { return State{ static_cast<int>(p_beam.near_stone()), static_cast<int>(p_beam.far_stone()) }; };
	const auto reachable = [&](const Counterpoise &p_from) {
		std::set<State> seen{ key(p_from) };
		std::vector<Counterpoise> open{ p_from };
		while (!open.empty()) {
			const Counterpoise at = open.back();
			open.pop_back();
			for (int move = 0; move < 4; move++) {
				Counterpoise next = at;
				const int direction = move % 2 == 0 ? -1 : 1;
				if ((move < 2 ? next.push_near(direction) : next.push_far(direction)) && seen.insert(key(next)).second) {
					open.push_back(next);
				}
			}
		}
		return seen;
	};
	Counterpoise start;
	start.drop_near();
	start.drop_far();
	const std::set<State> all = reachable(start);
	CHECK(all.size() == 6);
	for (const State &state : all) {
		Counterpoise there;
		there.drop_near();
		there.drop_far();
		// Walk there the long way: every pair is found by the search above, so replay it.
		std::vector<Counterpoise> open{ there };
		std::set<State> seen{ key(there) };
		while (key(there) != state) {
			there = open.back();
			open.pop_back();
			for (int move = 0; move < 4 && key(there) != state; move++) {
				Counterpoise next = there;
				if ((move < 2 ? next.push_near(move % 2 ? 1 : -1) : next.push_far(move % 2 ? 1 : -1)) && seen.insert(key(next)).second) {
					open.push_back(next);
				}
			}
		}
		CHECK(reachable(there) == all);
	}
}

TEST_CASE("each way of turning the stones sends the water to one place, and only one to the well") {
	int wells = 0;
	for (int combination = 0; combination < 18; combination++) {
		Channels water;
		const int faces[] = { combination % 2, combination / 2 % 3, combination / 6 };
		for (std::size_t i = 0; i < DIVERTERS; i++) {
			for (int turn = 0; turn < faces[i]; turn++) {
				water.turn(i);
			}
			CHECK(water.face(i) == faces[i]);
		}
		wells += water.outlet() == Outlet::Float ? 1 : 0;
	}
	CHECK(wells == 1);
}

TEST_CASE("turning every stone he meets once, there and back, does not reach the well") {
	Channels lap;
	Channels back;
	const std::size_t way[] = { 0, 1, 2, 1, 0 };
	for (int i = 0; i < 6; i++) {
		lap.turn(static_cast<std::size_t>(i % 3));
		CHECK(lap.outlet() != Outlet::Float);
	}
	for (const std::size_t stone : way) {
		back.turn(stone);
		CHECK(back.outlet() != Outlet::Float);
	}
	for (std::size_t stone = 0; stone < DIVERTERS; stone++) {
		Channels one;
		for (int i = 0; i < 12; i++) {
			one.turn(stone);
			CHECK(one.outlet() != Outlet::Float);
		}
	}
}

TEST_CASE("the water leaves what it filled, and lifts the counterweight once") {
	Channels water;
	CHECK(water.level(Outlet::Drowned) == 1.0);
	water.turn(0);
	CHECK(water.outlet() == Outlet::Crack);
	water.turn(1);
	water.turn(1);
	CHECK(water.outlet() == Outlet::Bowl);
	CHECK_FALSE(water.update(10.0));
	CHECK(water.level(Outlet::Drowned) == 0.0);
	CHECK(water.level(Outlet::Bowl) == 1.0);
	water.turn(2);
	water.turn(2);
	CHECK_FALSE(water.update(1.0));
	CHECK(water.update(10.0));
	CHECK_FALSE(water.update(10.0));
	CHECK_FALSE(water.turn(0));
	CHECK(water.is_solved());
}

namespace {

Procession procession() {
	ProcessionParams params;
	params.gap_x = 2850.0f;
	params.left = 2740.0f;
	params.right = 2900.0f;
	params.stands = { LightStand{ 2760.0f, 0.0f, true }, LightStand{ 2930.0f, 0.0f, false }, LightStand{ 2960.0f, -36.0f, false } };
	Procession made;
	made.configure(params);
	return made;
}

float spot(float p_stand) {
	return p_stand + (2850.0f - p_stand) / 1.6f;
}

} // namespace

TEST_CASE("without his light on a stand there is no shadow and no answer") {
	Procession wall = procession();
	CHECK_FALSE(wall.shadow(2850.0f, 0.0f, 1).on_wall);
	CHECK(wall.commit(2850.0f, 0.0f, -1) == Answer::Nothing);
	CHECK(wall.misses() == 0);
}

TEST_CASE("the shadow must fill the place, with nothing over it, and face those who walk") {
	Procession wall = procession();
	wall.set_light(1);
	CHECK(wall.commit(spot(2930.0f) + 12.0f, 0.0f, -1) == Answer::Misplaced);
	CHECK(wall.commit(spot(2930.0f), 0.0f, 1) == Answer::WalksOn);
	CHECK(wall.misses() == 2);
	wall.set_light(0);
	CHECK(wall.commit(spot(2760.0f), 0.0f, -1) == Answer::Obstructed);
	wall.set_light(2);
	CHECK(wall.commit(spot(2960.0f), -36.0f, -1) == Answer::Misplaced);
	wall.set_light(1);
	CHECK(wall.commit(spot(2930.0f), 0.0f, -1) == Answer::Taken);
	CHECK(wall.commit(spot(2930.0f), 0.0f, -1) == Answer::Nothing);
	CHECK_FALSE(wall.set_light(0));
}

namespace {

Mural mural(std::vector<int> p_turns) {
	Mural made;
	made.configure({ { "...", "s.w", "...", "w.." }, { "...", "s.w", "...", "w.s" }, { "...", "...", "...", "w.s" } }, p_turns, "..w");
	return made;
}

} // namespace

TEST_CASE("the mural is whole in one arrangement of its panels, and says where it breaks in the rest") {
	int whole = 0;
	for (int a = 0; a < 4; a++) {
		for (int b = 0; b < 4; b++) {
			for (int c = 0; c < 4; c++) {
				const Mural made = mural({ a, b, c });
				const std::size_t expected = a != 0 ? 0 : b != 0 ? 1 : c != 0 ? 2 : 3;
				CHECK(made.first_break() == expected);
				whole += made.is_whole() ? 1 : 0;
			}
		}
	}
	CHECK(whole == 1);
}

TEST_CASE("four turns bring a panel round, and a fixed image does not move") {
	Mural made = mural({ 3, 2, 1 });
	CHECK(made.turn(0));
	CHECK(made.turns(0) == 0);
	made.turn(1);
	made.turn(1);
	made.turn(2);
	made.turn(2);
	CHECK_FALSE(made.is_whole());
	made.turn(2);
	CHECK(made.is_whole());
	made.fix();
	CHECK_FALSE(made.turn(0));
}
