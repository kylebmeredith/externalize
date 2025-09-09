from TDStoreTools import StorageManager
import TDFunctions as TDF

class Release:
	"""
	Release description
	"""
	def __init__(self, ownerComp):
		# The component to which this extension is attached
		self.ownerComp = ownerComp

	def unexternalizeOperator(self, op):
		if op.isCOMP:
			op.par.enableexternaltox = False
			op.par.externaltox = ""
			for child in op.children:
				self.unexternalizeOperator(child)
		
		elif op.isDAT:
			if op.par["file"] : op.par.file = ""
			if op.par["syncfile"] : op.par.syncfile = False

		return

	def Release(self):
		target = op(parent().par.Target)
		if (target == None) : return

		version = target.par.Toxversion.eval()
		digits = version.split(".")
		major = int(digits[0])
		minor = int(digits[1])
		patch = int(digits[2])

		selection = ui.messageBox(
			"Version", 
			"The current version is " + version + ". Would you like to increment the version?",
			buttons = ["major", "minor", "patch", "none"]
		)

		if selection == 0:
			major += 1
			minor = 0
			patch = 0
		elif selection == 1:
			minor += 1
			patch = 0
		elif selection == 2:
			patch += 1

		version = str(major) + "." + str(minor) + "." + str(patch)
		target.par.Toxversion = version

		target.save(target.par.externaltox)

		if (op(target.name)) : op(target.name).destroy()
		copy = parent().copy(target)
		copy.nodeX = 0
		copy.nodeY = 0

		# set all parameters to default
		for par in copy.customPars:
			if par.page == "About" : continue
			if par.defaultMode == ParMode.CONSTANT:
				par.mode = ParMode.CONSTANT
				par.val = par.default
			elif par.defaultMode == ParMode.EXPRESSION:
				par.mode = ParMode.EXPRESSION
				par.expr = par.defaultExpr
			elif par.defaultMode == ParMode.BIND:
				par.mode = ParMode.BIND
				par.bindExpr = par.defaultBindExpr

		self.unexternalizeOperator(copy)

		# copy.name = tdu.validName(f"{copy.name}_{version}")

		saveFolder = ui.chooseFolder(title="Choose Release Folder")
		savePath = f"{saveFolder}/{copy.name}_{version}.tox"
		copy.save(savePath)

		copy.destroy()
