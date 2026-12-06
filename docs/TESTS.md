# SSWAD test results

All tests are in `store/tests.py` and run with `python manage.py test`. GitHub Actions runs them on every push.

**Type:** ✅ positive (the normal path works), ❌ negative (bad input is refused), 🛡️ misuse (an attack from a misuser story is blocked).

**Actual result:** all 59 passed locally with SQLite and inside Docker with PostgreSQL.

## Sign-up, login and access

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_signup_always_makes_a_customer` | 🛡️ | Sign-up that sends `role=owner` still creates a customer | Pass |
| `test_signup_with_mismatched_passwords_creates_no_user` | ❌ | Form shown again, no user created | Pass |
| `test_signup_refuses_a_common_password` | ❌ | `password123` refused, no user created | Pass |
| `test_password_shorter_than_10_is_refused` | ❌ | A 9-character password refused | Pass |
| `test_right_password_logs_in` | ✅ | User is logged in | Pass |
| `test_wrong_password_shows_an_error` | ❌ | "Wrong username or password", not logged in | Pass |
| `test_five_wrong_passwords_lock_the_account` | 🛡️ | After 5 wrong passwords even the right one is refused (429, "Account locked") | Pass |
| `test_logged_out_user_is_sent_to_login` | 🛡️ | `/` redirects to `/login/` | Pass |
| `test_logged_out_user_is_sent_to_login_from_owner_page` | 🛡️ | `/owner/` redirects to `/login/` | Pass |
| `test_user_without_a_role_gets_403` | 🛡️ | 403 | Pass |
| `test_customer_gets_403_on_owner_page` | 🛡️ | 403 | Pass |
| `test_wholesaler_cannot_open_the_shop` | 🛡️ | 403 | Pass |
| `test_loader_cannot_open_the_delivery_list` | 🛡️ | 403 | Pass |

## Prices and calendar

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_worked_example` | ✅ | Rice: cost $1.29, price $16.65, profit $3.36 | Pass |
| `test_dal_price_not_a_cent_off` | ✅ | Dal: price $5.25, profit $0.74 | Pass |
| `test_item_with_no_margin_is_not_for_sale` | ❌ | Item marked not for sale | Pass |
| `test_late_refund` | ✅ | One rice cancelled late refunds $15.02 | Pass |
| `test_february_closes_on_the_23rd` | ✅ | 23 in February, 25 otherwise | Pass |
| `test_december_delivers_on_january_3rd` | ✅ | 3 January next year | Pass |

## Order rules

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_cannot_order_more_than_stock` | ❌ | "Only 5 left this month" | Pass |
| `test_price_comes_from_the_server` | 🛡️ | Cart price equals the server's price | Pass |
| `test_cannot_change_cart_after_ordering_closes` | ❌ | "Ordering for this month is closed." | Pass |
| `test_cannot_place_order_without_an_address` | ❌ | "Add your address on the Address page first." | Pass |
| `test_cancel_before_noon_cutoff_gives_full_refund` | ✅ | Refund equals the full price | Pass |
| `test_late_cancel_keeps_delivery_cost_and_fee` | ✅ | Refund is the late refund, less than the full price | Pass |
| `test_non_cancellable_item_is_locked_after_cutoff` | ❌ | "This item can't be cancelled now." | Pass |

## Customer pages

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_shop_shows_sswad_price_and_hides_no_margin_items` | ✅ | SSWAD price shown, no-margin item hidden | Pass |
| `test_price_sent_by_the_browser_is_ignored` | 🛡️ | A posted price of $0.01 is ignored | Pass |
| `test_asking_for_too_many_shows_only_n_left` | ❌ | "Only 20 left this month" | Pass |
| `test_non_number_quantity_is_refused` | ❌ | "Enter a whole number.", nothing added | Pass |
| `test_place_order_moves_cart_to_my_orders` | ✅ | "Order placed", status placed | Pass |
| `test_cannot_open_someone_elses_order` | 🛡️ | 404 on modify and cancel, order unchanged | Pass |
| `test_cancel_only_works_as_a_post` | 🛡️ | GET on cancel returns 405 | Pass |
| `test_bad_zip_code_is_refused_before_any_lookup` | ❌ | Error shown, map service never called | Pass |

## Owner and staff pages

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_owner_saving_costs_changes_prices` | ✅ | Higher pay raises the customer price | Pass |
| `test_owner_cannot_save_an_mpg_of_zero_or_less` | ❌ | MPG of 0 refused, old value kept | Pass |
| `test_wholesaler_stock_must_be_a_whole_number_of_0_or_more` | ❌ | −5 and 2.5 refused, 40 saved | Pass |
| `test_ticking_a_line_lowers_depot_stock_and_unticking_puts_it_back` | ✅ | Stock 5 → 2 → 5 | Pass |
| `test_cannot_tick_more_than_the_depot_has` | ❌ | "Only 5 …", line not ticked, stock unchanged | Pass |
| `test_load_list_shows_no_prices` | 🛡️ | Address shown, no prices | Pass |
| `test_driver_marks_a_stop_delivered` | ✅ | Status becomes delivered | Pass |

## Audit log and deployment settings

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_item_price_change_is_written_to_the_audit_log` | 🛡️ | Log entry records the store price change | Pass |
| `test_audit_log_cannot_be_edited_or_deleted_in_the_admin` | 🛡️ | Delete returns 403, entry unchanged | Pass |
| `test_load_tick_is_logged_with_who_did_it` | 🛡️ | Log entry names the loader | Pass |
| `test_https_and_cookie_settings_pass_djangos_deploy_check` | 🛡️ | `check --deploy` with `DEBUG=0` has no warnings | Pass |

## Session, security log, rate limits and password reset

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_idle_session_ends_after_30_minutes` | 🛡️ | Session lasts 30 minutes from the last click, then the user is sent to login | Pass |
| `test_session_cookie_ends_when_the_browser_closes` | 🛡️ | Session cookie has no expiry date, so the browser drops it on close | Pass |
| `test_failed_login_is_written_to_the_security_log` | 🛡️ | Failed login is logged with the username | Pass |
| `test_wrong_role_is_written_to_the_security_log` | 🛡️ | 403 and "Access denied for cust" logged | Pass |
| `test_sixth_signup_in_a_minute_is_blocked_and_logged` | 🛡️ | 6th sign-up gets 429 "Too many tries", only 5 users made, block logged | Pass |
| `test_signup_needs_an_email` | ❌ | Sign-up without an email creates no user | Pass |
| `test_password_reset_email_link_sets_a_new_password` | ✅ | Email sent, link sets the new password, the same link then says "not valid" | Pass |
| `test_password_reset_does_not_say_which_emails_exist` | 🛡️ | Unknown email shows the same "Check your email" page, no email sent | Pass |
| `test_sixth_reset_request_in_a_minute_is_blocked` | 🛡️ | 6th reset request gets 429 | Pass |

## Monthly jobs and map services

| Test | Type | Expected | Actual |
|---|---|---|---|
| `test_jobs_close_the_month_and_cancel_unplaced_carts` | ✅ | Month closed, cart cancelled | Pass |
| `test_orders_are_only_marked_paid_after_the_noon_cutoff` | ✅ | Unpaid before noon, paid after | Pass |
| `test_road_miles_converts_meters_and_sends_lon_lat` | ✅ | 16093.44 m → 10.0 miles, longitude first | Pass |
| `test_map_service_down_raises_map_error` | ❌ | Friendly map error | Pass |
| `test_unknown_address_raises_map_error` | ❌ | Friendly map error | Pass |
