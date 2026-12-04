package com.medibook.filter;

import jakarta.servlet.*;
import jakarta.servlet.annotation.WebFilter;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.util.Set;

/**
 * Protects every page except login and register.
 * No session / no patient_id  ->  redirect to login.jsp
 */
@WebFilter("/*")
public class AuthFilter implements Filter {
    private static final Set<String> PUBLIC_PATHS =
            Set.of("/login", "/login.jsp", "/register", "/register.jsp", "/logout");

    @Override
    public void doFilter(ServletRequest request, ServletResponse response, FilterChain chain)
            throws IOException, ServletException {
        HttpServletRequest req = (HttpServletRequest) request;
        HttpServletResponse resp = (HttpServletResponse) response;

        String path = req.getRequestURI().substring(req.getContextPath().length());
        boolean isPublic = PUBLIC_PATHS.contains(path) || path.startsWith("/css/")
                || path.startsWith("/js/") || path.startsWith("/images/");

        HttpSession session = req.getSession(false);
        boolean loggedIn = session != null && session.getAttribute("patient_id") != null;

        if (isPublic || loggedIn) {
            // don't let the browser cache protected pages (back button after logout)
            if (!isPublic) {
                resp.setHeader("Cache-Control", "no-store");
            }
            chain.doFilter(request, response);
        } else {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
        }
    }
}
