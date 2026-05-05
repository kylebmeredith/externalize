from TDStoreTools import StorageManager
import TDFunctions as TDF

class Release:
	"""
	Release description
	"""
	def __init__(self, ownerComp):
		# The component to which this extension is attached
		self.ownerComp = ownerComp
		self.target = None
		self.newName = None
		self.newVersion = None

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

	def onNameDialog(self, info):
		# Handle name dialog callback
		if info['button'] == 'OK':
			self.newName = info['enteredText']
			currentVersion = self.target.par.Toxversion.eval()
			
			# Now open the version dialog
			op.TDResources.PopDialog.OpenDefault(
				text='Update Version',
				title='Release',
				buttons=['OK', 'Cancel'],
				callback=self.onVersionDialog,
				textEntry=currentVersion,
				escButton=2,
				enterButton=1,
				escOnClickAway=True
			)
		# If Cancel, do nothing

	def onVersionDialog(self, info):
		# Handle version dialog callback
		if info['button'] == 'OK':
			self.newVersion = info['enteredText']
			# Now proceed with the release
			self.doRelease()
		# If Cancel, do nothing

	def doRelease(self):
		# Update the version
		self.target.par.Toxversion = self.newVersion

		self.target.save(self.target.par.externaltox)

		if (op(self.target.name)) : op(self.target.name).destroy()
		copy = parent().copy(self.target)
		copy.name = self.newName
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

		saveFolder = ui.chooseFolder(title="Choose Release Folder")
		savePath = f"{saveFolder}/{self.newName}_{self.newVersion}.tox"
		copy.save(savePath)

		copy.destroy()

	def Release(self):
		self.target = op(parent().par.Target)
		if (self.target == None) : return

		# Start by opening the name dialog
		op.TDResources.PopDialog.OpenDefault(
			text='Update Name',
			title='Release',
			buttons=['OK', 'Cancel'],
			callback=self.onNameDialog,
			textEntry=self.target.name,
			escButton=2,
			enterButton=1,
			escOnClickAway=True
		)
