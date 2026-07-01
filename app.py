from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

tasks = []
next_id = 1


@app.route("/")
def index():
    filter_param = request.args.get("filter", "all")
    error = request.args.get("error", "0")

    if filter_param == "active":
        visible = [t for t in tasks if not t["completed"]]
    elif filter_param == "completed":
        visible = [t for t in tasks if t["completed"]]
    else:
        filter_param = "all"
        visible = tasks

    return render_template(
        "index.html",
        tasks=visible,
        current_filter=filter_param,
        error=error == "1",
    )


@app.route("/add", methods=["POST"])
def add():
    global next_id
    text = request.form.get("text", "").strip()
    filter_param = request.form.get("filter", "all")

    if not text:
        return redirect(url_for("index", filter=filter_param, error=1))

    tasks.append({"id": next_id, "text": text, "completed": False})
    next_id += 1
    return redirect(url_for("index", filter=filter_param))


@app.route("/toggle/<int:task_id>", methods=["POST"])
def toggle(task_id):
    filter_param = request.form.get("filter", "all")
    for t in tasks:
        if t["id"] == task_id:
            t["completed"] = not t["completed"]
            break
    return redirect(url_for("index", filter=filter_param))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit(task_id):
    task = next((t for t in tasks if t["id"] == task_id), None)
    filter_param = request.args.get("filter", request.form.get("filter", "all"))

    if task is None:
        return redirect(url_for("index", filter=filter_param))

    if request.method == "POST":
        filter_param = request.form.get("filter", "all")
        text = request.form.get("text", "").strip()
        if not text:
            return render_template(
                "edit.html", task=task, current_filter=filter_param, error=True
            )
        task["text"] = text
        return redirect(url_for("index", filter=filter_param))

    return render_template(
        "edit.html", task=task, current_filter=filter_param, error=False
    )


if __name__ == "__main__":
    app.run(debug=True)
