import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useNavigate,
  useParams,
} from "react-router-dom";
import "./styles.css";
const carImageUrl = (image) => {
  if (!image) return "";
  if (import.meta.env.BASE_URL === "/Old-seeper/") {
    const filename = String(image).split("/").pop();
    return `${import.meta.env.BASE_URL}cars/${filename}`;
  }
  return image;
};

const getCookie = (name) =>
  document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`))
    ?.split("=")[1] || "";

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body) headers["Content-Type"] = "application/json";
  if ((options.method || "GET") !== "GET") {
    headers["X-CSRFToken"] = getCookie("csrftoken");
  }
  const response = await fetch(path, {
    ...options,
    headers,
    credentials: "same-origin",
  });
  const data = await response.json().catch(() => ({ error: "Invalid server response." }));
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

const money = (value) => `KSh ${Number(value || 0).toLocaleString()}`;
const dateLabel = (value) =>
  value ? new Date(value).toLocaleString("en-KE", { dateStyle: "medium", timeStyle: "short" }) : "";

function Header({ customer }) {
  const [open, setOpen] = useState(false);
  return (
    <header className="nav">
      <div className="nav-inner">
        <Link className="brand" to="/" aria-label="Lakeside Car Hire home">
          <span className="brand-mark">L</span>
          <span>Lakeside <b>Car Hire</b></span>
        </Link>
        <button className="menu" onClick={() => setOpen((value) => !value)} aria-label="Toggle navigation">☰</button>
        <nav className={open ? "nav-links open" : "nav-links"}>
          <NavLink to="/">Home</NavLink>
          <NavLink to="/fleet">Our Fleet</NavLink>
          <a href="/#about">About Us</a>
          <a href="/#services">Services</a>
          <a href="/#contact">Contact</a>
          {customer ? <Link className="nav-account" to="/dashboard">My Account</Link> : <Link className="nav-account" to="/auth">Login</Link>}
          <Link className="nav-book" to="/fleet">Book Now</Link>
        </nav>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="footer" id="contact">
      <div className="container footer-grid">
        <div><h3>Lakeside Car Hire</h3><p>Premium car hire and dependable travel across Kisumu and Kenya.</p></div>
        <div><h3>Explore</h3><Link to="/fleet">Our Fleet</Link><a href="/#about">About Us</a><a href="/#services">Services</a></div>
        <div><h3>Account</h3><Link to="/dashboard">My Dashboard</Link><Link to="/auth">Sign in</Link></div>
        <div><h3>Contact</h3><a href="tel:+254111528563">0111 528 563</a><a href="mailto:lakesidecarhire.kisumu@gmail.com">Email Lakeside</a><span>Tom Mboya Estate, Kisumu</span></div>
      </div>
      <div className="container footer-bottom"><span>© {new Date().getFullYear()} Lakeside Car Hire</span><span>Premium. Reliable. Personal.</span></div>
    </footer>
  );
}

function Message({ text, kind = "" }) {
  return text ? <div className={`message ${kind}`}>{text}</div> : null;
}

function Home({ customer }) {
  const [cars, setCars] = useState([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");
  const navigate = useNavigate();
  useEffect(() => {
    api("/api/cars/")
      .then((data) => setCars(data.cars || []))
      .finally(() => setLoading(false));
  }, []);
  const search = (event) => {
    event.preventDefault();
    navigate(`/fleet${q ? `?q=${encodeURIComponent(q)}` : ""}`);
  };
  return (
    <main>
      <section className="hero">
        <div className="hero-media" aria-hidden="true">
          {cars[2] ? <img src={carImageUrl(cars[2].img)} alt="" /> : null}
        </div>
        <div className="container hero-content">
          <p className="eyebrow">Premium Car Hire · Kisumu</p>
          <h1>Drive Your Journey.<br /><span>Experience the Difference.</span></h1>
          <p className="hero-lead">Executive, family and group-ready vehicles for dependable travel across Kisumu and Kenya.</p>
          <div className="hero-actions"><Link className="button gold" to="/fleet">Book Your Car</Link><a className="button outline-light" href="#featured">Explore Fleet</a></div>
        </div>
        <form className="search-panel" onSubmit={search}>
          <label><span>What are you looking for?</span><input value={q} onChange={(event) => setQ(event.target.value)} placeholder="Vehicle name or type" /></label>
          <label><span>Pickup date</span><input type="date" /></label>
          <label><span>Return date</span><input type="date" /></label>
          <button className="button navy" type="submit">Search Vehicles</button>
        </form>
      </section>
      <section className="section" id="featured">
        <div className="container">
          <div className="section-heading"><div><p className="eyebrow">The Lakeside Collection</p><h2>Featured vehicles</h2></div><Link className="button outline" to="/fleet">View full fleet</Link></div>
          {loading ? <div className="empty">Loading vehicles...</div> : (
            <div className="fleet-grid">
              {cars.slice(0, 3).map((car) => <VehicleCard key={car.id} car={car} />)}
            </div>
          )}
        </div>
      </section>
      <section className="section light" id="about">
        <div className="container">
          <div className="section-heading"><div><p className="eyebrow">Why Lakeside</p><h2>Travel with confidence</h2></div></div>
          <div className="why-grid">
            {[
              ["01", "Professionally maintained", "Every vehicle is serviced and inspected before handover."],
              ["02", "Flexible pickup", "Use our office, Kisumu airport, or a verified custom location."],
              ["03", "Clear daily pricing", "Know the vehicle and driver rates before you confirm."],
              ["04", "Local support", "Direct assistance from our Kisumu team throughout your rental."],
            ].map(([icon, title, copy]) => <article className="why-card" key={title}><span className="why-icon">{icon}</span><h3>{title}</h3><p>{copy}</p></article>)}
          </div>
        </div>
      </section>
      <section className="section" id="services">
        <div className="container"><p className="eyebrow">How It Works</p><h2>From search to journey</h2><div className="steps"><article><span>01</span><h3>Choose your vehicle</h3><p>Compare real specifications and daily rates.</p></article><article><span>02</span><h3>Reserve securely</h3><p>Submit a validated booking under your account.</p></article><article><span>03</span><h3>Track your rental</h3><p>Follow status updates from your dashboard.</p></article></div></div>
      </section>
      <section className="section light">
        <div className="container"><p className="eyebrow">Client Stories</p><h2>Trusted for every kind of journey</h2><div className="testimonials">{[
          ["★★★★★", "Professional, punctual and easy to communicate with.", "Sarah W. · United Kingdom"],
          ["★★★★★", "Clear pricing and a clean vehicle for our family trip.", "James O. · Milimani"],
          ["★★★★★", "The team handled our business travel professionally.", "Brian K. · Kisumu"],
        ].map(([stars, quote, name]) => <article key={name}><div className="stars">{stars}</div><p>{quote}</p><strong>{name}</strong></article>)}</div></div>
      </section>
    </main>
  );
}

function VehicleCard({ car }) {
  return (
    <article className="vehicle-card">
      <Link to={`/fleet/${car.id}`}>
        <div className="vehicle-media"><img src={carImageUrl(car.img)} alt={car.name} loading="lazy" /><span>{car.category}</span></div>
        <div className="vehicle-body"><p className="eyebrow">{car.manufacturer || "Toyota"}</p><h3>{car.name}</h3><p>{car.use}</p><div className="vehicle-specs"><span>{car.seats} seats</span><span>{car.transmission}</span><span>{car.fuel}</span></div><div className="vehicle-price"><strong>{money(car.price)}</strong><small>/ day</small></div></div>
      </Link>
    </article>
  );
}

function Fleet() {
  const [cars, setCars] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState(new URLSearchParams(window.location.search).get("q") || "");
  const [category, setCategory] = useState("");
  const [sort, setSort] = useState("recommended");
  const [minimum, setMinimum] = useState("");
  const [maximum, setMaximum] = useState("");
  const load = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (search) params.set("q", search);
    if (category) params.set("category", category);
    api(`/api/cars/?${params}`).then((data) => setCars(data.cars || [])).finally(() => setLoading(false));
  };
  useEffect(load, []);
  let shown = [...cars];
  if (minimum) shown = shown.filter((car) => car.price >= Number(minimum));
  if (maximum) shown = shown.filter((car) => car.price <= Number(maximum));
  if (sort === "low") shown.sort((a, b) => a.price - b.price);
  if (sort === "high") shown.sort((a, b) => b.price - a.price);
  if (sort === "name") shown.sort((a, b) => a.name.localeCompare(b.name));
  return (
    <main className="page-main">
      <header className="page-hero"><div className="container"><p className="eyebrow gold">Lakeside Fleet</p><h1>Choose your drive.</h1><p>Executive, family and group-ready vehicles for Kisumu and Kenya.</p></div></header>
      <section className="section"><div className="container fleet-layout">
        <aside className="filter"><h3>Refine fleet</h3><label>Search<input value={search} onChange={(event) => setSearch(event.target.value)} /></label><label>Category<select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option><option value="sedan">Sedan</option><option value="mpv">MPV</option><option value="suv">SUV</option><option value="van">Van</option></select></label><label>Minimum price<input type="number" min="0" value={minimum} onChange={(event) => setMinimum(event.target.value)} /></label><label>Maximum price<input type="number" min="0" value={maximum} onChange={(event) => setMaximum(event.target.value)} /></label><label>Sort<select value={sort} onChange={(event) => setSort(event.target.value)}><option value="recommended">Recommended</option><option value="low">Price: low to high</option><option value="high">Price: high to low</option><option value="name">Name</option></select></label><button className="button navy" type="button" onClick={load}>Apply filters</button></aside>
        <section><div className="section-heading compact"><div><p className="eyebrow">Available Vehicles</p><h2>{shown.length} vehicle(s)</h2></div></div>{loading ? <div className="empty">Loading vehicles...</div> : shown.length ? <div className="fleet-grid two">{shown.map((car) => <VehicleCard key={car.id} car={car} />)}</div> : <div className="empty">No matching vehicles.</div>}</section>
      </div></section>
    </main>
  );
}

function AuthPage({ onCustomer }) {
  const [mode, setMode] = useState("login");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const form = new FormData(event.currentTarget);
    const body = Object.fromEntries(form.entries());
    try {
      const path = mode === "login" ? "/api/auth/login/" : "/api/auth/register/";
      const data = await api(path, { method: "POST", body: JSON.stringify(body) });
      onCustomer(data.customer);
      navigate("/dashboard");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <main className="auth-main">
      <div className="auth-card">
        <p className="eyebrow">Lakeside account</p><h1>{mode === "login" ? "Welcome back" : "Create your account"}</h1>
        <div className="auth-tabs"><button className={mode === "login" ? "active" : ""} onClick={() => setMode("login")} type="button">Sign in</button><button className={mode === "register" ? "active" : ""} onClick={() => setMode("register")} type="button">Register</button></div>
        <Message text={message} kind="error" />
        <form onSubmit={submit}>
          {mode === "register" && <div className="form-grid"><label>First name<input name="first_name" autoComplete="given-name" required /></label><label>Last name<input name="last_name" autoComplete="family-name" required /></label></div>}
          <label>Email<input name="email" type="email" autoComplete="email" required /></label>
          {mode === "register" && <label>Phone<input name="phone" type="tel" autoComplete="tel" required /></label>}
          <label>Password<input name="password" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} minLength={8} required /></label>
          <button className="button navy full" disabled={busy} type="submit">{busy ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"}</button>
        </form>
      </div>
    </main>
  );
}

function VehicleDetail({ customer, onCustomer }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [car, setCar] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pickupDate, setPickupDate] = useState("");
  const [returnDate, setReturnDate] = useState("");
  const [pickupTime, setPickupTime] = useState("09:00");
  const [returnTime, setReturnTime] = useState("09:00");
  const [withDriver, setWithDriver] = useState(false);
  const [pickupLocation, setPickupLocation] = useState("");
  const [customLocation, setCustomLocation] = useState("");
  const [dropoffLocation, setDropoffLocation] = useState("Our Office - Tom Mboya Estate");
  const [notes, setNotes] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    api("/api/cars/")
      .then((data) => setCar((data.cars || []).find((item) => item.id === Number(id))))
      .finally(() => setLoading(false));
    const now = new Date();
    const format = (date) => date.toISOString().slice(0, 10);
    setPickupDate(format(now));
    const future = new Date(now);
    future.setDate(future.getDate() + 2);
    setReturnDate(format(future));
  }, [id]);

  const days = (() => {
    if (!pickupDate || !returnDate) return 0;
    const start = new Date(`${pickupDate}T${pickupTime}`);
    const end = new Date(`${returnDate}T${returnTime}`);
    return Math.max(0, Math.ceil((end - start) / 86400000));
  })();
  const vehicleSubtotal = car ? days * car.price : 0;
  const driverSubtotal = withDriver ? days * 2000 : 0;

  const book = async (event) => {
    event.preventDefault();
    setMessage("");
    if (!customer) {
      navigate("/auth");
      return;
    }
    if (!days) {
      setMessage("Return date and time must be after pickup.");
      return;
    }
    try {
      const data = await api("/api/bookings/", {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
        body: JSON.stringify({
          vehicle_id: Number(id),
          pickup_date: pickupDate,
          pickup_time: pickupTime,
          return_date: returnDate,
          return_time: returnTime,
          with_driver: withDriver,
          pickup_location: pickupLocation,
          custom_location: customLocation,
          dropoff_location: dropoffLocation,
          notes,
        }),
      });
      setMessage(`Booking ${data.booking.order_number} received.`);
      setTimeout(() => navigate("/dashboard"), 700);
    } catch (error) {
      setMessage(error.message);
    }
  };

  if (loading) return <main className="page-main"><div className="container empty">Loading vehicle...</div></main>;
  if (!car) return <main className="page-main"><div className="container empty">This vehicle is unavailable.</div></main>;
  return (
    <main className="page-main detail-page">
      <header className="detail-hero"><div className="container"><p><Link to="/">Home</Link> / <Link to="/fleet">Fleet</Link> / {car.name}</p></div></header>
      <section className="section"><div className="container detail-grid">
        <div>
          <div className="detail-gallery"><img src={carImageUrl(car.img)} alt={`Real ${car.name} vehicle`} /><span>Vehicle photograph</span></div>
          <article className="vehicle-description"><p className="eyebrow">{car.category} · {car.manufacturer}</p><h2>{car.name}</h2><p>{car.use}. Specifications and availability are supplied from the Lakeside fleet database.</p><div className="feature-list"><span>{car.seats} seats</span><span>{car.transmission}</span><span>{car.fuel}</span><span>{money(car.week)} / week</span></div></article>
        </div>
        <aside className="booking-card"><p className="eyebrow">Daily rental</p><div className="daily">{money(car.price)}</div><small>/ 24 hours</small>
          <form onSubmit={book}>
            <div className="form-grid"><label>Pickup date<input type="date" value={pickupDate} onChange={(event) => setPickupDate(event.target.value)} required /></label><label>Pickup time<input type="time" value={pickupTime} onChange={(event) => setPickupTime(event.target.value)} required /></label><label>Return date<input type="date" value={returnDate} onChange={(event) => setReturnDate(event.target.value)} required /></label><label>Return time<input type="time" value={returnTime} onChange={(event) => setReturnTime(event.target.value)} required /></label></div>
            <label>Pickup location<select value={pickupLocation} onChange={(event) => setPickupLocation(event.target.value)} required><option value="">Select pickup</option><option>Our Office - Tom Mboya Estate</option><option>Kisumu Airport KSM</option><option>Custom Location</option></select></label>
            {pickupLocation === "Custom Location" && <label>Custom map link<input type="url" value={customLocation} onChange={(event) => setCustomLocation(event.target.value)} required /></label>}
            <label>Drop-off location<input value={dropoffLocation} onChange={(event) => setDropoffLocation(event.target.value)} required /></label>
            <label>Driver option<select value={withDriver ? "true" : "false"} onChange={(event) => setWithDriver(event.target.value === "true")}><option value="false">Self drive</option><option value="true">With driver</option></select></label>
            <label>Notes<textarea rows="2" maxLength="1000" value={notes} onChange={(event) => setNotes(event.target.value)} /></label>
            <div className="summary"><div><span>Rental days</span><b>{days}</b></div><div><span>Vehicle</span><b>{money(vehicleSubtotal)}</b></div><div><span>Driver</span><b>{money(driverSubtotal)}</b></div><div className="total"><span>Total</span><b>{money(vehicleSubtotal + driverSubtotal)}</b></div></div>
            <Message text={message} kind={message.includes("received") ? "success" : "error"} />
            <button className="button gold full" type="submit">Request Booking</button>
          </form>
        </aside>
      </div></section>
    </main>
  );
}

function Dashboard({ customer, onCustomer }) {
  const [bookings, setBookings] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [profile, setProfile] = useState(customer);
  const [message, setMessage] = useState("");
  useEffect(() => {
    if (!customer) return;
    api("/api/bookings/").then((data) => setBookings(data.bookings || []));
    api("/api/notifications/").then((data) => setNotifications(data.notifications || []));
  }, [customer]);
  useEffect(() => setProfile(customer), [customer]);

  const cancel = async (id) => {
    if (!window.confirm("Cancel this pending booking?")) return;
    try {
      await api(`/api/bookings/${id}/cancel/`, { method: "POST" });
      setBookings((items) => items.map((item) => item.id === id ? { ...item, status: "cancelled", status_label: "Cancelled" } : item));
    } catch (error) {
      setMessage(error.message);
    }
  };
  const saveProfile = async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const data = await api("/api/auth/me/", { method: "PATCH", body: JSON.stringify(Object.fromEntries(form.entries())) });
      setProfile(data.customer);
      onCustomer(data.customer);
      setMessage("Profile updated.");
    } catch (error) {
      setMessage(error.message);
    }
  };
  const markRead = async (id) => {
    await api(`/api/notifications/${id}/read/`, { method: "POST" });
    setNotifications((items) => items.map((item) => item.id === id ? { ...item, is_read: true } : item));
  };
  const signOut = async () => {
    await api("/api/auth/logout/", { method: "POST" });
    onCustomer(null);
  };

  if (!customer) {
    return <main className="auth-main"><div className="auth-card"><p className="eyebrow">Private dashboard</p><h1>Sign in to continue</h1><p>Your bookings and notifications are only visible to you.</p><Link className="button navy" to="/auth">Sign in / Register</Link></div></main>;
  }
  const counts = ["pending", "confirmed", "processing", "completed", "cancelled"].reduce((all, status) => {
    all[status] = bookings.filter((item) => item.status === status).length;
    return all;
  }, {});
  return (
    <main className="page-main dashboard-page">
      <header className="dashboard-hero"><div className="container"><p className="eyebrow gold">Customer Dashboard</p><h1>Welcome, {customer.first_name}</h1></div></header>
      <section className="section"><div className="container dashboard-layout">
        <aside className="sidebar"><a className="active" href="#overview">Overview</a><a href="#bookings">Bookings</a><a href="#profile">Profile</a><a href="#notifications">Notifications</a><button type="button" onClick={signOut}>Sign out</button></aside>
        <div id="overview" className="dashboard-content">
          <div className="stat-grid">{[["Pending", counts.pending], ["Confirmed", counts.confirmed], ["Processing", counts.processing], ["Completed", counts.completed], ["Cancelled", counts.cancelled]].map(([label, value]) => <article key={label}><small>{label}</small><strong>{value}</strong></article>)}</div>
          <section id="bookings"><div className="section-heading compact"><div><p className="eyebrow">Rental history</p><h2>My bookings</h2></div><Link className="button navy" to="/fleet">Book another car</Link></div><div className="booking-table">{bookings.length ? bookings.map((booking) => <article className="booking-row" key={booking.id}><div><strong>{booking.order_number}</strong><small>{booking.vehicle}</small></div><div><small>Pickup</small><b>{dateLabel(booking.pickup_at)}</b></div><div><small>Total</small><b>{money(booking.total_amount)}</b></div><span className={`pill ${booking.status}`}>{booking.status_label}</span>{booking.status === "pending" && <button className="button outline" type="button" onClick={() => cancel(booking.id)}>Cancel</button>}</article>) : <div className="empty">No bookings yet.</div>}</div></section>
          <section id="profile" className="profile-card"><h2>Profile</h2><Message text={message} kind={message.includes("updated") ? "success" : "error"} /><form onSubmit={saveProfile}><div className="form-grid"><label>First name<input name="first_name" defaultValue={profile?.first_name || ""} required /></label><label>Last name<input name="last_name" defaultValue={profile?.last_name || ""} required /></label></div><label>Phone<input name="phone" defaultValue={profile?.phone || ""} required /></label><label>Address<input name="address" defaultValue={profile?.address || ""} /></label><button className="button navy" type="submit">Save profile</button></form></section>
          <section id="notifications"><h2>Notifications</h2>{notifications.length ? notifications.map((item) => <article className="notification" key={item.id}><b>{item.is_read ? "" : "● "}</b>{item.message}<small>{dateLabel(item.created_at)}</small>{!item.is_read && <button className="button outline" type="button" onClick={() => markRead(item.id)}>Mark read</button>}</article>) : <p>No notifications yet.</p>}</section>
        </div>
      </div></section>
    </main>
  );
}

function App() {
  const [customer, setCustomer] = useState(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    api("/api/auth/me/")
      .then((data) => setCustomer(data.customer))
      .catch(() => setCustomer(null))
      .finally(() => setReady(true));
  }, []);
  useEffect(() => {
    const onScroll = () => document.querySelector(".nav")?.classList.toggle("scrolled", window.scrollY > 24);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  if (!ready) return <div className="app-loading"><div className="loader" /><p>Loading Lakeside...</p></div>;
  return (
    <HashRouter>
      <Header customer={customer} />
      <Routes>
        <Route path="/" element={<Home customer={customer} />} />
        <Route path="/fleet" element={<Fleet />} />
        <Route path="/fleet/:id" element={<VehicleDetail customer={customer} onCustomer={setCustomer} />} />
        <Route path="/auth" element={<AuthPage onCustomer={setCustomer} />} />
        <Route path="/dashboard" element={<Dashboard customer={customer} onCustomer={setCustomer} />} />
        <Route path="*" element={<main className="auth-main"><div className="auth-card"><h1>Page not found</h1><Link className="button navy" to="/">Return home</Link></div></main>} />
      </Routes>
      <Footer />
    </HashRouter>
  );
}

createRoot(document.getElementById("root")).render(<React.StrictMode><App /></React.StrictMode>);


