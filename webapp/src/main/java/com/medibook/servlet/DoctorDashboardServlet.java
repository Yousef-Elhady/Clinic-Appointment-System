package com.medibook.servlet;

import com.google.gson.*;
import com.medibook.util.ApiClient;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.*;

@WebServlet("/doctor-dashboard")
public class DoctorDashboardServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        HttpSession session = req.getSession();
        req.setAttribute("message", session.getAttribute("flash"));
        String error = (String) session.getAttribute("flashError");
        session.removeAttribute("flash");
        session.removeAttribute("flashError");

        int doctorId = QuoteServlet.toId(req.getParameter("doctor_id"));
        String date = req.getParameter("date") == null ? "" : req.getParameter("date").trim();

        List<Map<String, Object>> doctors = new ArrayList<>();
        List<Map<String, Object>> rows = null;     

        try {
            // doctor picker
            ApiClient.Result dr = ApiClient.get(AppConfig.get("service.doctor.url") + "/api/doctors");
            if (dr.status != 200) {
                QuoteServlet.fail(req, resp, dr.errorMessage());
                return;
            }
            for (JsonElement el : JsonParser.parseString(dr.body).getAsJsonArray()) {
                doctors.add(QuoteServlet.toMap(el.getAsJsonObject()));
            }

            if (doctorId > 0 && !date.isEmpty()) {
                try {
                    LocalDate.parse(date);
                } catch (DateTimeParseException e) {
                    error = "Please choose a valid date.";
                }
                if (error == null) {
                    rows = new ArrayList<>();
                    ApiClient.Result ar = ApiClient.get(AppConfig.get("service.appointment.url")
                            + "/api/appointments?doctor_id=" + doctorId
                            + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8));
                    if (ar.status != 200) {
                        QuoteServlet.fail(req, resp, ar.errorMessage());
                        return;
                    }
                    boolean patientServiceDown = false;
                    for (JsonElement el : JsonParser.parseString(ar.body).getAsJsonArray()) {
                        JsonObject a = el.getAsJsonObject();
                        Map<String, Object> m = QuoteServlet.toMap(a);
                        if (!a.has("patient_name") && a.has("patient_id") && !patientServiceDown) {
                            try {
                                ApiClient.Result pr = ApiClient.get(AppConfig.get("service.patient.url")
                                        + "/api/patients/" + a.get("patient_id").getAsInt());
                                if (pr.status == 200 && pr.json().has("name")) {
                                    m.put("patient_name", pr.json().get("name").getAsString());
                                }
                            } catch (IOException e) {
                                patientServiceDown = true;
                            }
                        }
                        m.putIfAbsent("patient_name", "-");
                        rows.add(m);
                    }
                    rows.sort(Comparator.comparing(
                            (Map<String, Object> m) -> String.valueOf(m.get("start_time"))));
                }
            }
        } catch (IOException e) {
            QuoteServlet.fail(req, resp, ApiClient.UNAVAILABLE_MSG);
            return;
        } catch (RuntimeException e) {
            QuoteServlet.fail(req, resp, "Unexpected response from a backend service.");
            return;
        }

        req.setAttribute("doctors", doctors);
        req.setAttribute("selectedDoctorId", doctorId > 0 ? Integer.valueOf(doctorId) : null);
        req.setAttribute("date", date);
        req.setAttribute("rows", rows);
        req.setAttribute("error", error);
        req.getRequestDispatcher("/doctor.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        HttpSession session = req.getSession();
        int id = QuoteServlet.toId(req.getParameter("appointment_id"));
        String doctorId = req.getParameter("doctor_id") == null ? "" : req.getParameter("doctor_id");
        String date = req.getParameter("date") == null ? "" : req.getParameter("date");

        if (id < 0) {
            QuoteServlet.fail(req, resp, "Invalid appointment.");
            return;
        }
        try {
            ApiClient.Result r = ApiClient.put(AppConfig.get("service.appointment.url")
                    + "/api/appointments/" + id + "/complete");
            if (r.status == 200) {
                session.setAttribute("flash", "Appointment #" + id + " marked completed.");
            } else if (r.status == 409) {
                session.setAttribute("flashError", r.errorMessage());
            } else {
                QuoteServlet.fail(req, resp, r.errorMessage());
                return;
            }
            resp.sendRedirect(req.getContextPath() + "/doctor-dashboard?doctor_id="
                    + URLEncoder.encode(doctorId, StandardCharsets.UTF_8)
                    + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8));
        } catch (IOException e) {
            QuoteServlet.fail(req, resp, ApiClient.UNAVAILABLE_MSG);
        } catch (RuntimeException e) {
            QuoteServlet.fail(req, resp, "Unexpected response from the Appointment Service.");
        }
    }
}