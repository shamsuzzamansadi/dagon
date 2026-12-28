#include "core/flee.hpp"

#include "doctest.h"

using namespace dagon::core;

TEST_CASE("the sea waits while it rises, then comes on at its speed") {
	const TideParams tide;
	CHECK(tide_front(tide, 0.0) == doctest::Approx(4540.0));
	CHECK(tide_front(tide, 2.5) == doctest::Approx(4540.0));
	CHECK(tide_front(tide, 3.5) == doctest::Approx(4476.0));
	CHECK(tide_front(tide, 12.5) == doctest::Approx(3900.0));
}

TEST_CASE("the front never moves back, even with a negative speed or time") {
	TideParams tide;
	tide.speed = -10.0f;
	CHECK(tide_front(tide, 50.0) == doctest::Approx(4540.0));
	CHECK(tide_front(TideParams{}, -3.0) == doctest::Approx(4540.0));
}

TEST_CASE("standing still at the ledge, the sea has him in under five seconds") {
	const TideParams tide;
	const float ledge = 4420.0f;
	CHECK(flee_end(tide, 4.0, tide_front(tide, 4.0), ledge, 30.0) == FleeEnd::None);
	CHECK(flee_end(tide, 4.4, tide_front(tide, 4.4), ledge, 30.0) == FleeEnd::Overtaken);
}

TEST_CASE("running flat out to the collapse point keeps well ahead of it") {
	const TideParams tide;
	// The route measured about 10.2 s from the ledge to x = 3760, hopping three falls of rock.
	for (double t = 0.0; t <= 10.2; t += 0.05) {
		const float x = static_cast<float>(4420.0 - 660.0 * (t / 10.2));
		REQUIRE(flee_end(tide, t, tide_front(tide, t), x, 30.0) == FleeEnd::None);
	}
	CHECK(tide_front(tide, 10.2) - 3760.0f > 250.0f);
}

TEST_CASE("losing a few seconds at the rock makes it close, and losing more lets it catch him") {
	const TideParams tide;
	auto caught = [&](double lost) {
		for (double t = 0.0; t <= 10.2 + lost; t += 0.05) {
			const double moving = t < 1.0 ? t : (t < 1.0 + lost ? 1.0 : t - lost);
			const float x = static_cast<float>(4420.0 - 660.0 * (moving / 10.2));
			if (flee_end(tide, t, tide_front(tide, t), x, 30.0) == FleeEnd::Overtaken) {
				return true;
			}
		}
		return false;
	};
	CHECK_FALSE(caught(3.0));
	CHECK(caught(6.0));
}

TEST_CASE("the fallback ends a flee that nothing else ends") {
	const TideParams tide;
	CHECK(flee_end(tide, 29.9, tide_front(tide, 29.9), -1.0e9f, 30.0) == FleeEnd::None);
	CHECK(flee_end(tide, 30.0, tide_front(tide, 30.0), -1.0e9f, 30.0) == FleeEnd::Fallback);
}

TEST_CASE("being reached comes before the fallback when both are true") {
	CHECK(flee_end(TideParams{}, 40.0, tide_front(TideParams{}, 40.0), 4500.0f, 30.0) == FleeEnd::Overtaken);
}

TEST_CASE("it stays at his back however well he runs, and never gives ground") {
	TideParams tide;
	tide.max_lead = 300.0f;
	float front = tide.start_x;
	float sailor = 4300.0f;
	for (int step = 0; step < 60 * 30; step++) {
		const double elapsed = step / 60.0;
		sailor -= 70.0f / 60.0f;
		const float next = follow_front(tide, elapsed, 1.0 / 60.0, front, sailor);
		CHECK(next <= front);
		front = next;
		if (elapsed > 4.0) {
			CHECK(front - sailor <= 300.01f);
		}
		CHECK(flee_end(tide, elapsed, front, sailor, 1000.0) == FleeEnd::None);
	}
	CHECK(follow_front(tide, 40.0, 0.0, front, sailor + 500.0f) <= front);

	// He stops. It comes on at once, slowly enough to find his way in, and it does get to him.
	double stood = 0.0;
	while (flee_end(tide, 30.0 + stood, front, sailor, 1000.0) == FleeEnd::None && stood < 60.0) {
		const float next = follow_front(tide, 30.0 + stood, 1.0 / 60.0, front, sailor);
		CHECK(next < front);
		front = next;
		stood += 1.0 / 60.0;
	}
	CHECK(stood > 8.0);
	CHECK(stood < 20.0);
}
