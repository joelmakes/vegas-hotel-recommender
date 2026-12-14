const starButtons = document.querySelectorAll(".star-button");
const starsInput = document.getElementById("stars");
const starValue = document.getElementById("star-value");

starButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const rating = Number(button.dataset.rating);

    // Store the selected minimum rating
    starsInput.value = rating;

    // Update the displayed rating
    starValue.textContent = `${rating} stars and above`;

    // Update which stars are highlighted
    starButtons.forEach((star) => {
      const starRating = Number(star.dataset.rating);
      const selected = starRating <= rating;

      star.classList.toggle("selected", selected);
      star.setAttribute("aria-pressed", String(starRating === rating));
    });
  });
});

const resultsSection = document.getElementById("recommendations");

// Hide old recommendations when starting a new search
resultsSection.hidden = true;

/* ===== HOTEL PREFERENCE FORM ===== */

// Get our HTML form
const hotelForm = document.getElementById("hotel-form");

// Listen for the user clicking Find My Hotels
hotelForm.addEventListener("submit", async function (event) {
  // Prevent the browser from refreshing the page
  event.preventDefault();

  // Collect dropdown selections
  const continent = document.getElementById("continent").value;
  const season = document.getElementById("season").value;
  const traveler = document.getElementById("traveler").value;

  // Collect selected minimum star rating
  const stars = Number(document.getElementById("stars").value);

  // Collect all checked amenities
  const checkedAmenities = document.querySelectorAll(
    'input[name="amenities"]:checked',
  );

  const amenities = Array.from(checkedAmenities).map(
    (checkbox) => checkbox.value,
  );

  // Build the request that our Python model expects
  const preferences = {
    user_continent: continent,
    period_of_stay: season,
    traveler_type: traveler,
    min_stars: stars,
    required_amenities: amenities,
  };

  // AWS API Gateway endpoint
  const API_URL =
    "https://csi0c046d9.execute-api.us-east-1.amazonaws.com/recommend";

  // Hide previous recommendations
  resultsSection.hidden = true;

  try {
    // Send the user's preferences to AWS Lambda
    const response = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(preferences),
    });

    // Check whether the HTTP request succeeded
    if (!response.ok) {
      throw new Error(`HTTP error: ${response.status}`);
    }

    // Convert the JSON response to a JavaScript object
    const data = await response.json();

    // For now, verify the actual predictions

    // Confirm that AWS returned a valid results array
    if (!Array.isArray(data.results)) {
      throw new Error("Invalid recommendation response");
    }

    const statusMessage = document.getElementById("status-message");

    if (data.results.length > 0) {
      // Create the hotel recommendation cards
      renderHotelCards(data.results);
      statusMessage.textContent = "";
    } else {
      // No hotels matched the requested preferences
      document.getElementById("hotel-results").replaceChildren();
      statusMessage.textContent =
        "No hotels matched your preferences. Try changing your filters.";
    }

    // Reveal the Recommended Hotels section
    resultsSection.hidden = false;
  } catch (error) {
    console.error("Failed to retrieve recommendations:", error);
    alert("Unable to retrieve hotel recommendations. Please try again.");
  }
});

/* ===== DISPLAY HOTEL RECOMMENDATIONS ===== */

function renderHotelCards(hotels) {
  const hotelResults = document.getElementById("hotel-results");

  // Remove recommendations from previous searches
  hotelResults.replaceChildren();

  // Create one card for each recommended hotel
  hotels.forEach((hotel, index) => {
    const card = document.createElement("article");
    card.classList.add("hotel-card");

    const title = document.createElement("h3");
    title.textContent = `${index + 1}. ${hotel.hotel_name}`;

    const stars = document.createElement("p");
    stars.textContent = `Hotel Rating: ${hotel.hotel_stars} stars`;

    const score = document.createElement("p");
    score.textContent = `Predicted Score: ${Number(hotel.predicted_score).toFixed(3)}`;

    // Only display amenities available at this hotel
    const availableAmenities = Object.entries(hotel.amenities)
      .filter(([name, available]) => available)
      .map(([name]) => name);

    const amenities = document.createElement("p");
    amenities.textContent = `Amenities: ${availableAmenities.join(", ")}`;

    card.append(title, stars, score, amenities);

    hotelResults.appendChild(card);
  });
}
