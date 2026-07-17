import streamlit as st
import pickle
import requests
import time

session = requests.Session()

session.headers.update({
    "accept": "application/json",
    "User-Agent": "Mozilla/5.0"
})

# 1. Page configuration
st.set_page_config(
    page_title="Movie Recommender",
    page_icon="🎬",
    layout="wide"
)

# 2. CSS (HERE)
st.markdown("""
<style>

/* Background */
.stApp{
    background:#032541;
}
h1,h2,h3,h4,h5,h6,p,label,span{
    color:white !important;
}
/* Navbar */
.navbar{
    display:flex;
    justify-content:space-between;
    align-items:center;
    background:#031d33;
    padding:18px 40px;
    border-radius:15px;
    margin-bottom:25px;
}

.logo{
    color:#01B4E4;
    font-size:30px;
    font-weight:bold;
}

.menu{
    color:white;
    font-size:18px;
}

/* Hero Banner */
.hero{
    height:380px;
    border-radius:20px;
    background:
        linear-gradient(rgba(3,37,65,.8),rgba(3,37,65,.4)),
        url("https://images.unsplash.com/photo-1489599849927-2ee91cede3ba");
    background-size:cover;
    background-position:center;
    display:flex;
    flex-direction:column;
    justify-content:center;
    padding-left:70px;
    margin-bottom:30px;
}

.hero h1{
    color:white;
    font-size:65px;
}

.hero h3{
    color:white;
}
            
/* ================= BUTTON ================= */

.stButton > button{
    background:#01B4E4;
    color:white !important;
    border:none;
    border-radius:30px;
    padding:10px 20px;
    font-weight:bold;
    width:100%;
    transition:0.3s;
}

.stButton > button:hover{
    background:#90CEA1;
    color:black !important;
}

/* ========================================== */
/* Trending Carousel */

.trending-container{
    display:flex;
    overflow-x:auto;
    gap:20px;
    padding:15px 5px;
    scroll-behavior:smooth;
}

.trending-container::-webkit-scrollbar{
    height:8px;
}

.trending-container::-webkit-scrollbar-thumb{
    background:#01B4E4;
    border-radius:20px;
}

.trending-card{
    min-width:180px;
    max-width:180px;
    flex-shrink:0;
    transition:.3s;
}

.trending-card:hover{
    transform:translateY(-8px);
}

.trending-card img{
    width:180px;
    height:270px;
    object-fit:cover;
    border-radius:15px;
    box-shadow:0 8px 20px rgba(0,0,0,.4);
}

.trending-card h4{
    color:white;
    margin-top:10px;
    font-size:18px;
}

.trending-card p{
    color:#bfc9d3;
    margin-top:-5px;
}
            
</style>
""", unsafe_allow_html=True)

# -------------------- Load Data --------------------
with open("movie_data.pkl", "rb") as file:
    movies, cosine_sim = pickle.load(file)


st.markdown("""
<div class="navbar">
    <div class="logo">🎬 MovieVerse</div>
    <div class="menu">
        Home &nbsp;&nbsp;&nbsp;
        Trending &nbsp;&nbsp;&nbsp;
        Top Rated
    </div>
</div>
""", unsafe_allow_html=True)
# -------------------- Recommendation Function --------------------
def get_recommendations(title):
    if not title:
        return None

    movie_match = movies[movies["title"] == title]

    if movie_match.empty:
        st.error(f"Movie '{title}' not found.")
        return None

    idx = movie_match.index[0]

    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    sim_scores = sim_scores[1:11]

    movie_indices = [i[0] for i in sim_scores]

    return movies.iloc[movie_indices][["title", "movie_id"]]

@st.cache_data(ttl=86400)
def fetch_movie_details(movie_id):
    api_key = "7bd00f277825a2cf39c704fcd96d84a6"

    url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={api_key}"

    headers = {
        "accept": "application/json",
        "User-Agent": "Mozilla/5.0"
    }

    for attempt in range(3):
        try:
            response = requests.get(url,timeout=20)
            response.raise_for_status()

            data = response.json()

            return {
                "poster": "https://image.tmdb.org/t/p/w500" + data["poster_path"] if data.get("poster_path") else None,
                "rating": data.get("vote_average", "N/A"),
                "overview": data.get("overview", "Overview not available."),
                "release_date": data.get("release_date", "N/A"),
                "runtime": data.get("runtime", "N/A"),
                "genres": ", ".join(g["name"] for g in data.get("genres", [])),
                "language": data.get("original_language", "").upper()
            }

        except requests.exceptions.RequestException as e:
            print(f"Attempt {attempt+1} failed for {movie_id}: {e}")

            if attempt < 2:
                time.sleep(2)

    return None





@st.cache_data(ttl=86400)
def fetch_trailer(movie_id):
    api_key = "7bd00f277825a2cf39c704fcd96d84a6"

    url = f"https://api.themoviedb.org/3/movie/{movie_id}/videos?api_key={api_key}"

    headers = {
        "accept": "application/json",
        "User-Agent": "Mozilla/5.0"
    }

    try:
        response = requests.get(url,timeout=20)
        response.raise_for_status()

        data = response.json()

        if not data.get("results"):
            return None

        # Official YouTube trailer
        for video in data["results"]:
            if (
                video["site"] == "YouTube"
                and video["type"] == "Trailer"
                and video.get("official", False)
            ):
                return f"https://www.youtube.com/watch?v={video['key']}"

        # Any YouTube trailer
        for video in data["results"]:
            if (
                video["site"] == "YouTube"
                and video["type"] == "Trailer"
            ):
                return f"https://www.youtube.com/watch?v={video['key']}"

        # Any YouTube video
        for video in data["results"]:
            if video["site"] == "YouTube":
                return f"https://www.youtube.com/watch?v={video['key']}"

        return None
    except requests.exceptions.RequestException:
        return None
    

@st.cache_data(ttl=3600)
def get_trending(time_window="Week"):
    api_key = "7bd00f277825a2cf39c704fcd96d84a6"

    url = f"https://api.themoviedb.org/3/trending/movie/{time_window}?api_key={api_key}"

    response = requests.get(url)
    response.raise_for_status()

    return response.json()["results"]



@st.cache_data(ttl=3600)
def get_latest_trailers():
    api_key = "7bd00f277825a2cf39c704fcd96d84a6"

    url = f"https://api.themoviedb.org/3/movie/popular?api_key={api_key}"

    movies = requests.get(url).json()["results"]

    trailers = []

    for movie in movies:
        video_url = f"https://api.themoviedb.org/3/movie/{movie['id']}/videos?api_key={api_key}"

        try:
            videos = requests.get(video_url).json()["results"]

            for video in videos:
                if (
                    video["site"] == "YouTube"
                    and video["type"] == "Trailer"
                ):
                    trailers.append({
                        "title": movie["title"],
                        "overview": movie["overview"],
                        "poster": "https://image.tmdb.org/t/p/w500" + movie["backdrop_path"],
                        "youtube": f"https://www.youtube.com/watch?v={video['key']}"
                    })
                    break

        except:
            pass

        if len(trailers) == 4:
            break

    return trailers


@st.dialog("🎬 Official Trailer", width="large")
def show_trailer(trailer):
    st.video(trailer["youtube"])

    st.markdown(f"### {trailer['title']}")
    st.write(trailer["overview"])

    if st.button("Close"):
        st.rerun()


# -------------------- Streamlit UI --------------------

st.markdown("""
<div class="hero">

<h1>Welcome.</h1>

<h3>Millions of movies, TV shows and people to discover.</h3>

</div>
""", unsafe_allow_html=True)

# ===================== ADD TRENDING HERE =====================

col1, col2 = st.columns([1,4])

with col1:
    st.subheader("🔥 Trending")

with col2:
    period = st.radio(
        "Trending Period",
        ["Today", "This Week"],
        horizontal=True,
        label_visibility="collapsed",
        key="trending_period"
    )

time_window = "day" if period == "Today" else "week"

trending = get_trending(time_window)

cards = ""

for movie in trending:

    poster = (
        "https://image.tmdb.org/t/p/w500"
        + movie["poster_path"]
        if movie["poster_path"]
        else ""
    )

    cards += f"""
    <div class="trending-card">
        <img src="{poster}">
        <h4>{movie['title']}</h4>
        <p>{movie['release_date']}</p>
    </div>
    """

st.markdown(
    f"""
    <div class="trending-container">
        {cards}
    </div>
    """,
    unsafe_allow_html=True
)

# ===================== END TRENDING =====================

st.markdown("---")

st.subheader("🎬 Latest Trailers")

trailers = get_latest_trailers()

cols = st.columns(4)

for col, trailer in zip(cols, trailers):
    with col:

        st.image(
            trailer["poster"],
            use_container_width=True)

        st.markdown(
            f"""
            <h4 style="text-align:center;color:white">
                {trailer['title']}
            </h4>
            """,
            unsafe_allow_html=True)

        st.write(trailer["overview"][:80] + "...")

        if st.button("▶ Play Trailer", key=f"play_{trailer['title']}"):
            show_trailer(trailer)
# Search Box
selected_movie = st.selectbox(
    "Search Movie",
    movies["title"].tolist(),
    index=None,
    placeholder="🔍 Search for a movie..."
)

if st.button("Show Recommendation",key="show_recommendation"):
    if selected_movie is None:
        st.warning("Please select a movie first.")
    else:
        st.session_state["recommendations"] = get_recommendations(selected_movie)
if "recommendations" in st.session_state:

    recommendations = st.session_state["recommendations"]

    st.subheader("🎬 Top 10 Recommended Movies")

    for i in range(0, len(recommendations), 5):

        cols = st.columns(5)

        for col, (_, row) in zip(cols, recommendations.iloc[i:i+5].iterrows()):

            details = fetch_movie_details(row["movie_id"])
            if details is None:
              details = {
                  "poster": "https://via.placeholder.com/300x450?text=No+Poster",
                  "rating": "N/A",
                    "overview": "Movie information unavailable.",
                    "release_date": "N/A",
                    "runtime": "N/A",
                    "genres": "Unknown","language": "N/A"
    }

            with col:

                st.image(details["poster"], width=200)

                st.markdown(
                    f"""
                    <h4 style="
                        color:white;
                        text-align:center;
                        margin-top:10px;
                        margin-bottom:5px;
                        font-weight:700;
                    ">
                        {row['title']}
                    </h4>
                    """,
                    unsafe_allow_html=True
)


                # st.caption(details["overview"][:250] + "...")
                st.markdown(
                    f"<p style='color:white;font-size:14px;'>{details['overview'][:250]}...</p>",
                    unsafe_allow_html=True)

                if st.button("ℹ More Info", key=f"btn_{row['movie_id']}"):

                    st.session_state["movie"] = details
                    st.session_state["title"] = row["title"]
                    st.session_state["movie_id"] = row["movie_id"]
if "movie" in st.session_state:

    movie = st.session_state["movie"]

    st.markdown("---")

    st.header(f"🎬 {st.session_state['title']}")

    left, right = st.columns([1,2])

    with left:
        st.image(movie["poster"], width=320)

    with right:
        st.markdown(f"## ⭐ {movie['rating']}/10")
        st.write(f"📅 **Release Date:** {movie['release_date']}")
        st.write(f"🎭 **Genres:** {movie['genres']}")
        st.write(f"⏱ **Runtime:** {movie['runtime']} Minutes")
        st.write(f"🌍 **Language:** {movie['language']}")
        st.markdown("### 📝 Overview")
        st.write(movie["overview"])

    st.markdown("---")

    trailer = fetch_trailer(st.session_state["movie_id"])

    if trailer:
        st.subheader("🎥 Official Trailer")
        st.video(trailer)
    else:
        st.warning("Trailer not available.")
